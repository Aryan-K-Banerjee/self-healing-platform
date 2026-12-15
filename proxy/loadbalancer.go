package main

import (
	"net/http"
	"sync"
	"time"
)

type LoadBalancer struct {
	Backends []*Backend
	mu       sync.Mutex
}

func (lb *LoadBalancer) AddBackend(backend *Backend) {
	lb.Backends = append(lb.Backends, backend)
}

// weighted Round Robin
func (lb *LoadBalancer) NextBackend() *Backend {
	lb.mu.Lock()
	defer lb.mu.Unlock() //ensure the mutex ends when this function ends

	var selected *Backend
	totalWeight := 0

	for _, backend := range lb.Backends {
		if backend.Weight == 0 || !backend.IsHealthy() {
			backend.CurrentWeight = 0
			continue
		}

		backend.CurrentWeight += backend.Weight
		totalWeight += backend.Weight

		if selected == nil || backend.CurrentWeight > selected.CurrentWeight {
			selected = backend
		}
	}

	if selected != nil {
		selected.CurrentWeight -= totalWeight
	}

	return selected
}

func (lb *LoadBalancer) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	backend := lb.NextBackend()

	if backend == nil {
		http.Error(w, "No Available Backends", http.StatusServiceUnavailable)
		return
	}

	start := time.Now()

	backend.Metrics.ActiveRequests.Add(1)
	defer backend.Metrics.ActiveRequests.Add(-1)

	recorder := &ResponseRecorder{
		ResponseWriter: w,
		StatusCode:     http.StatusOK,
	}

	backend.Proxy.ServeHTTP(recorder, r)

	duration := time.Since(start)

	backend.Metrics.TotalRequests.Add(1)
	backend.Metrics.TotalDuration.Add(uint64(duration.Nanoseconds()))

	if recorder.StatusCode >= 200 && recorder.StatusCode < 300 {
		backend.Metrics.SuccessRequests.Add(1)
	}

	if recorder.StatusCode >= 500 {
		backend.Metrics.FailedRequests.Add(1)
	}
}
