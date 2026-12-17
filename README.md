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

## Phase 2: Reverse Proxy and Load Balancing

I implemented a reverse proxy in Go using the standard library's HTTP forwarding functionality. I created a backend pool where each backend stores its address, forwarding mechanism, health status, traffic weight and request metrics.

### Load Balancing

I initially implemented a basic round-robin algorithm using an atomic counter to handle concurrent requests. I then moved to smooth weighted round-robin to allow different backends to receive different proportions of traffic. Since this algorithm modifies multiple shared variables, I replaced the atomic counter with a mutex to ensure thread safety during backend selection.

### Health Checks

I implemented active health checks using a separate goroutine for each backend. Each goroutine checks the backend's readiness endpoint every five seconds and updates its health status using an atomic boolean. Unhealthy backends are excluded from routing and their traffic is redistributed among the remaining backends. Once a backend recovers, it automatically rejoins the rotation.

### Request Metrics

Since readiness checks alone cannot detect application errors or high latency, I implemented per-backend request metrics. I created a wrapper around Go's ResponseWriter to capture HTTP status codes while preserving the original response functionality. The proxy tracks request counts, successful and failed requests, active requests, error rates and average latency through a JSON `/metrics` endpoint.

### Testing

I wrote nine automated tests covering weighted distribution, concurrent backend selection, unhealthy backend exclusion, recovery, HTTP forwarding and metric collection. All nine tests passed with Go's race detector enabled. I also manually tested backend failures, recovery and traffic redistribution.

### Docker Containerization

I containerized the Go application using a multi-stage Docker build, resulting in an image with a content size of approximately 10 MB. I moved backend configuration to environment variables and used Docker Compose to run the proxy and three backend instances on a shared network. The backend instances communicate with the proxy through Docker's internal DNS, with only the proxy's port published to the host.

The next phase will focus on implementing a distributed task queue that can manage background jobs, retries and failure recovery.

## Phase 3: Distributed Task Queue

I implemented a distributed task queue in Python using Redis Streams. The purpose of this system is to allow multiple independent workers to execute background tasks reliably without needing to directly communicate with each other.

### Task Production and Execution

I created a Task dataclass to represent tasks with unique IDs, payloads, timestamps and retry counts. The producer serializes these tasks and submits them to a Redis Stream. Workers use Redis consumer groups to retrieve tasks, execute the corresponding handlers and acknowledge successful completion.

### Failure Recovery and Retries

I implemented automatic recovery using XAUTOCLAIM, which allows workers to recover unfinished tasks from other workers after a specified idle period. Tasks that fail during execution are retried up to three times before being moved to a dead-letter queue along with their failure information. I used Redis transactions to group requeuing and acknowledgement operations.

### Task Tracking and Idempotency

I used Redis Hashes to track individual task statuses, retry counts, worker identities and errors. Workers check whether a task has already reached a terminal state before executing it, preventing unnecessary repeated execution of finished tasks. I also used Redis WATCH to prevent duplicate submissions. The system currently provides at-least-once processing with basic duplicate suppression.

### Testing and Containerization

I wrote nine automated tests covering task serialization, handler execution, retries, acknowledgement and duplicate suppression. I also manually verified distributed execution, interrupted worker recovery and permanent task failures.

I containerized the workers and integrated them with our existing Docker Compose configuration. Redis uses a persistent volume and append-only persistence, and the worker service can be scaled independently. I verified the integration by running two worker containers that successfully processed 12 tasks with no pending entries remaining.