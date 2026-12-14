package main

import (
	"log"
	"net/http"
)

func main() {
	lb := &LoadBalancer{}

	addresses := []string{
		"http://127.0.0.1:8001",
		"http://127.0.0.1:8002",
		"http://127.0.0.1:8003",
	}

	//turning the addresses into backends and adding to the load balancer
	for _, address := range addresses {
		backend, err := NewBackend(address)

		if err != nil {
			log.Fatal(err)
		}

		lb.AddBackend(backend)
		log.Println("Registered Backend", address)
	}

	http.Handle("/", lb)

	log.Println("Proxy listening on port 8080")

	err := http.ListenAndServe(":8080", nil)

	if err != nil {
		log.Fatal(err)
	}
}
