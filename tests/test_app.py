import os
import sys
import subprocess
import pytest
from fastapi.testclient import TestClient

import app.main as main

client = TestClient(main.app)


# Basic endpoint tests

def test_root(monkeypatch):
    monkeypatch.setattr(main, "ERROR_RATE", 0.0)
    monkeypatch.setattr(main, "LATENCY_MS", 0)

    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {"Hello": "World"}


def test_version(monkeypatch):
    monkeypatch.setattr(main, "APP_VERSION", "2.0")
    monkeypatch.setattr(main, "INSTANCE_ID", "test-instance")

    response = client.get("/version")

    assert response.status_code == 200
    assert response.json() == {
        "version": "2.0",
        "instance_id": "test-instance"
    }


def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_ready(monkeypatch):
    monkeypatch.setattr(main, "READY", True)

    response = client.get("/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


# Failure simulation tests

def test_root_failure(monkeypatch):
    monkeypatch.setattr(main, "ERROR_RATE", 1.0)
    monkeypatch.setattr(main, "LATENCY_MS", 0)

    response = client.get("/")

    assert response.status_code == 500
    assert response.json() == {"detail": "Simulated Failure"}


def test_intermittent_failure(monkeypatch):
    monkeypatch.setattr(main, "ERROR_RATE", 0.5)
    monkeypatch.setattr(main, "LATENCY_MS", 0)

    monkeypatch.setattr(main.random, "random", lambda: 0.3)
    assert client.get("/").status_code == 500

    monkeypatch.setattr(main.random, "random", lambda: 0.7)
    assert client.get("/").status_code == 200


def test_latency(monkeypatch):
    monkeypatch.setattr(main, "ERROR_RATE", 0.0)
    monkeypatch.setattr(main, "LATENCY_MS", 500)

    sleep_calls = []

    monkeypatch.setattr(main.time, "sleep", sleep_calls.append)

    response = client.get("/")

    assert response.status_code == 200
    assert sleep_calls == [0.5]


def test_not_ready(monkeypatch):
    monkeypatch.setattr(main, "READY", False)

    response = client.get("/ready")

    assert response.status_code == 503
    assert response.json() == {"detail": "Simulated not Ready"}


def test_health_during_failure(monkeypatch):
    monkeypatch.setattr(main, "ERROR_RATE", 1.0)
    monkeypatch.setattr(main, "LATENCY_MS", 0)
    monkeypatch.setattr(main, "READY", False)

    assert client.get("/").status_code == 500
    assert client.get("/ready").status_code == 503
    assert client.get("/health").status_code == 200


# Initialization tests

def test_startup_failure():
    env = {
        **os.environ,
        "CRASH_ON_STARTUP": "true",
        "ERROR_RATE": "0.0",
        "LATENCY_MS": "0"
    }

    result = subprocess.run(
        [sys.executable, "-c", "import app.main"],
        env=env,
        capture_output=True,
        text=True
    )

    assert result.returncode != 0
    assert "RuntimeError" in result.stderr


# Configuration validation tests

@pytest.mark.parametrize("variable, value", [
    ("ERROR_RATE", "-0.1"),
    ("ERROR_RATE", "1.5"),
    ("LATENCY_MS", "-100")
])
def test_invalid_config(variable, value):
    env = {
        **os.environ,
        "ERROR_RATE": "0.0",
        "LATENCY_MS": "0",
        variable: value
    }

    result = subprocess.run(
        [sys.executable, "-c", "import app.config"],
        env=env,
        capture_output=True,
        text=True
    )

    assert result.returncode != 0
    assert "ValueError" in result.stderr