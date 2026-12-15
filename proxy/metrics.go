package main

import (
	"encoding/json"
	"net/http"
	"sync/atomic"
)

type Metrics struct {
	TotalRequests   atomic.Uint64
	SuccessRequests atomic.Uint64
	FailedRequests  atomic.Uint64
	TotalDuration   atomic.Uint64
	ActiveRequests  atomic.Int64
}

type BackendMetrics struct {
	URL             string  `json:"url"`
	Healthy         bool    `json:"healthy"`
	Weight          int     `json:"weight"`
	TotalRequests   uint64  `json:"total_requests"`
	SuccessRequests uint64  `json:"success_requests"`
	FailedRequests  uint64  `json:"failed_requests"`
	ActiveRequests  int64   `json:"active_requests"`
	ErrorRate       float64 `json:"error_rate"`
	AverageLatency  float64 `json:"average_latency_ms"`
}

type ResponseRecorder struct {
	http.ResponseWriter
	StatusCode int
}

func (r *ResponseRecorder) WriteHeader(code int) {
	if code >= 200 {
		r.StatusCode = code
	}
	r.ResponseWriter.WriteHeader(code)
}

func (r *ResponseRecorder) Unwrap() http.ResponseWriter {
	return r.ResponseWriter
}

func (b *Backend) GetMetrics() BackendMetrics {
	total := b.Metrics.TotalRequests.Load()
	success := b.Metrics.SuccessRequests.Load()
	failed := b.Metrics.FailedRequests.Load()
	duration := b.Metrics.TotalDuration.Load()

	errorRate := 0.0
	averageLatency := 0.0

	if total > 0 {
		errorRate = float64(failed) / float64(total)
		averageLatency = float64(duration) / float64(total) / 1e6
	}

	return BackendMetrics{
		URL:             b.URL.String(),
		Healthy:         b.IsHealthy(),
		Weight:          b.Weight,
		TotalRequests:   total,
		SuccessRequests: success,
		FailedRequests:  failed,
		ActiveRequests:  b.Metrics.ActiveRequests.Load(),
		ErrorRate:       errorRate,
		AverageLatency:  averageLatency,
	}
}

func (lb *LoadBalancer) MetricsHandler(w http.ResponseWriter, r *http.Request) {
	metrics := []BackendMetrics{}

	for _, backend := range lb.Backends {
		metrics = append(metrics, backend.GetMetrics())
	}

	w.Header().Set("Content-Type", "application/json")
	json.NewEncoder(w).Encode(metrics)
}
