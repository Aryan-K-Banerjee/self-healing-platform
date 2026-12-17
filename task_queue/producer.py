import redis

from task_queue.config import REDIS_URL, TASK_STREAM
from task_queue.models import Task


class TaskProducer:
    def __init__(self):
        self.client = redis.Redis.from_url(
            REDIS_URL, decode_responses=True
        )

    def submit(self, task: Task) -> str:
        entry_id = self.client.xadd(
            TASK_STREAM, task.to_dict()
        )
        return entry_id


if __name__ == "__main__":
    producer = TaskProducer()

    tasks = [
        Task("collect_logs", {"service": "stable-app"}),
        Task("diagnose", {"service": "faulty-app"}),
        Task("rollback", {"service": "faulty-app"}),
    ]

    for task in tasks:
        entry_id = producer.submit(task)
        print(f"Submitted {task.task_type}: {entry_id}")