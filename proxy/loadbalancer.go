package main

import (
	"net/http"
	"sync"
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

	backend.Proxy.ServeHTTP(w, r)
}
