package main

import (
	"errors"
	"net/http/httputil"
	"net/url"
	"sync/atomic"
)

type Backend struct {
	URL           *url.URL
	Proxy         *httputil.ReverseProxy
	Weight        int
	CurrentWeight int
	Health        atomic.Bool
	Metrics       Metrics
}

func NewBackend(address string, weight int) (*Backend, error) {
	target, err := url.Parse(address)

	if err != nil {
		return nil, err
	}

	if weight < 0 {
		return nil, errors.New("weight must be non-negative")
	}

	backend := &Backend{
		URL:           target,
		Proxy:         httputil.NewSingleHostReverseProxy(target),
		Weight:        weight,
		CurrentWeight: 0,
	}

	backend.Health.Store(false)

	return backend, nil
}

func (b *Backend) IsHealthy() bool {
	return b.Health.Load()
}

func (b *Backend) SetHealthy(status bool) {
	b.Health.Store(status)
}
