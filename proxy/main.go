package main

import (
	"log"
	"net/http"
	"net/http/httputil"
	"net/url"
)



func main(){
	target, err := url.Parse("http://127.0.0.1:8001")
	
	if err != nil {
		log.Fatal(err)
	}

	proxy := httputil.NewSingleHostReverseProxy(target)
	http.Handle("/", proxy)
	log.Println("Proxy listening on port 8080")

	err = http.ListenAndServe(":8080", nil)

	if err != nil {
		log.Fatal(err)
	}

}