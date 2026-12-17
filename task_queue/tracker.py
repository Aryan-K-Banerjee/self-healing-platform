import time

from task_queue.models import Task


class TaskTracker:
    def __init__(self, client):
        self.client = client

    def get_key(self, task_id: str) -> str:
        return f"platform:task:{task_id}"

    def get_status(self, task_id: str) -> dict:
        return self.client.hgetall(self.get_key(task_id))

    def is_finished(self, task_id: str) -> bool:
        status = self.client.hget(
            self.get_key(task_id), "status"
        )

        return status in ("completed", "failed")

    def set_status(
        self,
        task: Task,
        status: str,
        worker: str = "",
        error: str = "",
        pipe=None,
    ):
        data = {
            "task_id": task.task_id,
            "task_type": task.task_type,
            "status": status,
            "attempts": str(task.attempts),
            "worker": worker,
            "error": error,
            "updated_at": str(time.time()),
        }

        connection = pipe if pipe is not None else self.client

        connection.hset(
            self.get_key(task.task_id),
            mapping=data,
        )