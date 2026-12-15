package main

import (
	"errors"
	"os"
	"strconv"
	"strings"
)

type BackendConfig struct {
	Address string
	Weight  int
}

func LoadConfig() ([]BackendConfig, error) {
	raw := os.Getenv("BACKENDS")

	if raw == "" {
		raw = "http://127.0.0.1:8001=70,http://127.0.0.1:8002=20,http://127.0.0.1:8003=10"
	}

	var configs []BackendConfig

	for _, entry := range strings.Split(raw, ",") {
		parts := strings.SplitN(strings.TrimSpace(entry), "=", 2)

		if len(parts) != 2 || parts[0] == "" {
			return nil, errors.New("invalid backend configuration")
		}

		weight, err := strconv.Atoi(parts[1])

		if err != nil || weight < 0 {
			return nil, errors.New("invalid backend weight")
		}

		configs = append(configs, BackendConfig{
			Address: parts[0],
			Weight:  weight,
		})
	}

	return configs, nil
}
