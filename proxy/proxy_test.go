package main

import (
	"net/http"
	"net/http/httptest"
	"testing"
)

func TestProxyForwarding(t *testing.T) {
	server := httptest.NewServer(http.HandlerFunc(
		func(w http.ResponseWriter, r *http.Request) {
			w.WriteHeader(http.StatusOK)
			w.Write([]byte("Backend response"))
		},
	))
	defer server.Close()

	backend, err := NewBackend(server.URL, 100)
	if err != nil {
		t.Fatal(err)
	}

	backend.SetHealthy(true)

	lb := &LoadBalancer{}
	lb.AddBackend(backend)

	request := httptest.NewRequest(http.MethodGet, "/", nil)
	response := httptest.NewRecorder()

	lb.ServeHTTP(response, request)

	if response.Code != http.StatusOK {
		t.Errorf("Expected status 200, got %d", response.Code)
	}

	if response.Body.String() != "Backend response" {
		t.Errorf("Unexpected response: %s", response.Body.String())
	}
}

func TestRequestMetrics(t *testing.T) {
	server := httptest.NewServer(http.HandlerFunc(
		func(w http.ResponseWriter, r *http.Request) {
			if r.URL.Path == "/fail" {
				w.WriteHeader(http.StatusInternalServerError)
				return
			}

			w.WriteHeader(http.StatusOK)
		},
	))
	defer server.Close()

	backend, err := NewBackend(server.URL, 100)
	if err != nil {
		t.Fatal(err)
	}

	backend.SetHealthy(true)

	lb := &LoadBalancer{}
	lb.AddBackend(backend)

	paths := []string{"/", "/", "/", "/fail"}

	for _, path := range paths {
		request := httptest.NewRequest(http.MethodGet, path, nil)
		response := httptest.NewRecorder()

		lb.ServeHTTP(response, request)
	}

	metrics := backend.GetMetrics()

	if metrics.TotalRequests != 4 {
		t.Error("Expected 4 total requests")
	}

	if metrics.SuccessRequests != 3 {
		t.Error("Expected 3 successful requests")
	}

	if metrics.FailedRequests != 1 {
		t.Error("Expected 1 failed request")
	}

	if metrics.ErrorRate != 0.25 {
		t.Error("Expected 25% error rate")
	}

	if metrics.ActiveRequests != 0 {
		t.Error("Expected 0 active requests")
	}

	if metrics.AverageLatency <= 0 {
		t.Error("Expected positive average latency")
	}
}

func TestNoAvailableBackends(t *testing.T) {
	lb := &LoadBalancer{}

	request := httptest.NewRequest(http.MethodGet, "/", nil)
	response := httptest.NewRecorder()

	lb.ServeHTTP(response, request)

	if response.Code != http.StatusServiceUnavailable {
		t.Errorf("Expected status 503, got %d", response.Code)
	}
}
