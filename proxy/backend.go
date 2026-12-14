package main

import (
	"net/http/httputil"
	"net/url"
)

type Backend struct {
	URL   *url.URL
	Proxy *httputil.ReverseProxy
}

func NewBackend(address string) (*Backend, error) {
	target, err := url.Parse(address)

	if err != nil {
		return nil, err
	}

	backend := &Backend{
		URL:   target,
		Proxy: httputil.NewSingleHostReverseProxy(target),
	}

	return backend, nil
}
