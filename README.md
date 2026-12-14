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

The next step is to write automated tests for the application and containerize it using Docker so that I can run and manage multiple instances independently.