package main

import (
	"errors"
	"net/http/httputil"
	"net/url"
)

type Backend struct {
	URL           *url.URL
	Proxy         *httputil.ReverseProxy
	Weight        int
	CurrentWeight int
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

	return backend, nil
}
