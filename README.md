# Self-Healing CI/CD and Infrastructure Platform

The goal of this project is to build an infrastructure platform that can automate the deployment, monitoring and recovery of applications. I will be implementing a custom reverse proxy, distributed task queue, automated deployment pipeline and a self-healing system that can detect and respond to application failures.

## Phase 1: Demo Application

The first thing to build is a demo app that we will test on. I started by building a simple REST API using Python and FastAPI. The purpose of this application is to have something that I can deploy across multiple instances and simulate different types of failures on.

The application currently has four endpoints:

- `/` — Simulates a normal application request.
- `/version` — Returns the application version and instance ID.
- `/health` — Checks whether the application is alive.
- `/ready` — Checks whether the application is ready to receive traffic.

I separated the configuration from the application logic using environment variables. This allows me to run multiple instances of the same application with different versions and behaviors without changing the source code.

### Failure Simulation

I implemented four configurable failure scenarios:

- `ERROR_RATE` — Probability of a request returning an HTTP 500 error.
- `LATENCY_MS` — Artificial delay added to each request to the root endpoint.
- `CRASH_ON_STARTUP` — Prevents the application from starting.
- `READY` — Determines whether the readiness endpoint returns HTTP 200 or 503.

The health endpoint remains unaffected by request failures and latency. This is on purpose since an application being alive does not necessarily mean it is functioning correctly. Later on, the monitoring and self-healing system will need to detect these issues using actual request metrics rather than relying solely on health checks.

Automated Testing

I wrote 13 automated tests using pytest and FastAPI's TestClient to verify the endpoints, failure simulation and configuration validation. I used monkeypatching to temporarily modify configuration variables and mock functions like random.random() and time.sleep(). This allows me to test failures and latency without relying on randomness or introducing actual delays during testing.

For startup failures and invalid configurations, I used separate Python processes since the configuration is loaded when the modules are first imported. All 13 tests passed in 0.45 seconds. These tests will eventually be integrated into the CI/CD pipeline.

### Docker Containerization

I containerized the application using Docker with a Python 3.13 slim base image and uv for dependency management. I separated dependency installation from copying the application code to take advantage of Docker's layer caching.

I then created three containers from the same image, each with different environment variables to simulate a stable, faulty and slow application. All three containers listen on port 8000 internally but are mapped to different ports on the host machine. I verified that the containers have independent instance IDs, configurations and behaviors while all reporting themselves as healthy.

These containers will serve as the backend instances for the reverse proxy in the next phase.