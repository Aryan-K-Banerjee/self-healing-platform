package main

import (
	"log"
	"net/http"
	"time"
)

var healthClient = &http.Client{
	Timeout: 2 * time.Second,
}

func (b *Backend) CheckHealth() bool {
	target := *b.URL
	target.Path = "/ready"

	response, err := healthClient.Get(target.String())

	if err != nil {
		return false
	}

	defer response.Body.Close()

	return response.StatusCode == http.StatusOK
}

func (lb *LoadBalancer) StartHealthChecks(interval time.Duration) {
	for _, backend := range lb.Backends {
		go func(b *Backend) {
			ticker := time.NewTicker(interval)
			defer ticker.Stop()

			for {
				healthy := b.CheckHealth()
				if healthy != b.IsHealthy() {
					log.Printf("Backend %s health changed: %t", b.URL, healthy)
				}
				b.SetHealthy(healthy)
				<-ticker.C
			}
		}(backend)
	}
}
