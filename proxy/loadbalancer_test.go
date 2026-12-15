package main

import (
	"sync"
	"sync/atomic"
	"testing"
)

func createTestLoadBalancer(t *testing.T) *LoadBalancer {
	t.Helper()

	lb := &LoadBalancer{}

	weights := []int{70, 20, 10}

	addresses := []string{
		"http://localhost:8001",
		"http://localhost:8002",
		"http://localhost:8003",
	}

	for i, address := range addresses {
		backend, err := NewBackend(address, weights[i])

		if err != nil {
			t.Fatal(err)
		}

		backend.SetHealthy(true)
		lb.AddBackend(backend)
	}

	return lb
}

func TestWeightedDistribution(t *testing.T) {
	lb := createTestLoadBalancer(t)

	counts := make(map[*Backend]int)

	for i := 0; i < 100; i++ {
		backend := lb.NextBackend()
		counts[backend]++
	}

	for _, backend := range lb.Backends {
		if counts[backend] != backend.Weight {
			t.Errorf(
				"Backend %s: expected %d requests, got %d",
				backend.URL,
				backend.Weight,
				counts[backend],
			)
		}
	}
}

func TestUnhealthyBackend(t *testing.T) {
	lb := createTestLoadBalancer(t)

	lb.Backends[1].SetHealthy(false)

	for i := 0; i < 100; i++ {
		backend := lb.NextBackend()

		if backend == nil {
			t.Fatal("No backend selected")
		}

		if backend == lb.Backends[1] {
			t.Fatal("Unhealthy backend was selected")
		}
	}
}

func TestBackendRecovery(t *testing.T) {
	lb := createTestLoadBalancer(t)

	backend := lb.Backends[1]

	backend.SetHealthy(false)

	for i := 0; i < 100; i++ {
		lb.NextBackend()
	}

	backend.SetHealthy(true)

	for i := 0; i < 100; i++ {
		if lb.NextBackend() == backend {
			return
		}
	}

	t.Fatal("Recovered backend was never selected")
}

func TestAllBackendsUnhealthy(t *testing.T) {
	lb := createTestLoadBalancer(t)

	for _, backend := range lb.Backends {
		backend.SetHealthy(false)
	}

	if lb.NextBackend() != nil {
		t.Fatal("Expected no available backends")
	}
}

func TestZeroWeightBackend(t *testing.T) {
	lb := createTestLoadBalancer(t)

	lb.Backends[1].Weight = 0

	for i := 0; i < 100; i++ {
		if lb.NextBackend() == lb.Backends[1] {
			t.Fatal("Zero-weight backend was selected")
		}
	}
}

func TestConcurrentSelection(t *testing.T) {
	lb := createTestLoadBalancer(t)

	var wg sync.WaitGroup
	var counts [3]atomic.Int64

	for i := 0; i < 1000; i++ {
		wg.Add(1)

		go func() {
			defer wg.Done()

			backend := lb.NextBackend()

			for j, b := range lb.Backends {
				if backend == b {
					counts[j].Add(1)
					break
				}
			}
		}()
	}

	wg.Wait()

	expected := []int64{700, 200, 100}

	for i, count := range expected {
		if counts[i].Load() != count {
			t.Errorf("Backend %d: expected %d, got %d",
				i, count, counts[i].Load())
		}
	}
}
