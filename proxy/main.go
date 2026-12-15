package main

import (
	"log"
	"net/http"
	"time"
)

func main() {
	lb := &LoadBalancer{}

	configs := []struct {
		Address string
		Weight  int
	}{

		{"http://127.0.0.1:8001", 70},
		{"http://127.0.0.1:8002", 20},
		{"http://127.0.0.1:8003", 10},
	}

	//turning the addresses into backends and adding to the load balancer
	for _, config := range configs {
		backend, err := NewBackend(config.Address, config.Weight)

		if err != nil {
			log.Fatal(err)
		}

		lb.AddBackend(backend)
		log.Println("Registered Backend:", config.Address, "Weight:", config.Weight)
	}

	lb.StartHealthChecks(5 * time.Second)

	http.HandleFunc("/metrics", lb.MetricsHandler)
	http.Handle("/", lb)

	log.Println("Proxy listening on port 8080")

	err := http.ListenAndServe(":8080", nil)

	if err != nil {
		log.Fatal(err)
	}
}
