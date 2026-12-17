import time


def collect_logs(payload: dict):
    service = payload["service"]
    print(f"Collecting logs for {service}")
    time.sleep(2)


def diagnose(payload: dict):
    service = payload["service"]
    print(f"Diagnosing {service}")
    time.sleep(3)


def rollback(payload: dict):
    service = payload["service"]
    print(f"Rolling back {service}")
    time.sleep(1)


HANDLERS = {
    "collect_logs": collect_logs,
    "diagnose": diagnose,
    "rollback": rollback,
}


def execute_task(task_type: str, payload: dict):
    handler = HANDLERS.get(task_type)

    if handler is None:
        raise ValueError(f"Unknown task type: {task_type}")

    handler(payload)