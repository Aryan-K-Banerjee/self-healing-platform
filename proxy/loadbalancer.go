package main

import (
	"net/http"
	"sync/atomic"
)

type LoadBalancer struct {
	Backends []*Backend
	current  atomic.Uint64
}

func (lb *LoadBalancer) AddBackend(backend *Backend) {
	lb.Backends = append(lb.Backends, backend)
}

// round robin load balancing
func (lb *LoadBalancer) NextBackend() *Backend {
	if len(lb.Backends) == 0 {
		return nil
	}
	index := (lb.current.Add(1) - 1) % uint64(len(lb.Backends))

	return lb.Backends[index]
}

func (lb *LoadBalancer) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	backend := lb.NextBackend()

	if backend == nil {
		http.Error(w, "No Available Backends", http.StatusServiceUnavailable)
		return
	}

	backend.Proxy.ServeHTTP(w, r)
}
