import json
import subprocess
import time

from collections import Counter
from urllib.request import urlopen
from urllib.error import URLError


PROXY_URL = "http://127.0.0.1:8080"


def get_json(path):
    with urlopen(f"{PROXY_URL}{path}", timeout=5) as response:
        return json.load(response)


def run(*args):
    return subprocess.check_output(
        args, text=True, timeout=30
    ).strip()


def wait_for(condition, description, timeout=60):
    deadline = time.monotonic() + timeout

    while time.monotonic() < deadline:
        try:
            if condition():
                print(f"PASS: {description}")
                return
        except (URLError, TimeoutError):
            pass

        time.sleep(1)

    raise RuntimeError(f"Timed out: {description}")


def get_health(service):
    for backend in get_json("/metrics"):
        if backend["url"] == f"http://{service}:8000":
            return backend["healthy"]

    return False


def test_startup():
    wait_for(
        lambda: all(
            get_health(service)
            for service in ["stable-app", "faulty-app", "slow-app"]
        ),
        "All backends healthy",
    )


def test_weighted_routing():
    counts = Counter(
        get_json("/version")["version"]
        for _ in range(100)
    )

    assert counts == {"1.0": 70, "2.0": 20, "3.0": 10}, counts

    print(f"PASS: Weighted routing {dict(counts)}")


def test_backend_recovery():
    run("docker", "compose", "stop", "faulty-app")

    wait_for(
        lambda: not get_health("faulty-app"),
        "Unhealthy backend detected",
    )

    for _ in range(20):
        assert get_json("/version")["version"] != "2.0"

    print("PASS: Unhealthy backend excluded")

    run("docker", "compose", "start", "faulty-app")

    wait_for(
        lambda: get_health("faulty-app"),
        "Backend recovered",
    )

    versions = [
        get_json("/version")["version"]
        for _ in range(20)
    ]

    assert "2.0" in versions

    print("PASS: Recovered backend receiving traffic")


def test_task_execution():
    task_id = run(
        "docker", "compose", "exec", "-T", "worker",
        "python", "-c",
        """
from task_queue.producer import TaskProducer
from task_queue.models import Task

task = Task("diagnose", {"service": "faulty-app"})
TaskProducer().submit(task)
print(task.task_id)
""",
    )

    def completed():
        status = run(
            "docker", "compose", "exec", "-T", "redis",
            "redis-cli", "--raw", "HGET",
            f"platform:task:{task_id}", "status",
        )

        return status == "completed"

    wait_for(completed, "Task successfully processed")


if __name__ == "__main__":
    test_startup()
    test_weighted_routing()
    test_backend_recovery()
    test_task_execution()

    print("All integration tests passed")