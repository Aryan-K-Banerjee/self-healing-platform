import redis

from task_queue.config import REDIS_URL, TASK_STREAM
from task_queue.models import Task
from task_queue.tracker import TaskTracker


class TaskProducer:
    def __init__(self):
        self.client = redis.Redis.from_url(
            REDIS_URL, decode_responses=True
        )
        self.tracker = TaskTracker(self.client)

    def submit(self, task: Task) -> str:
        with self.client.pipeline(transaction=True) as pipe:
            key = self.tracker.get_key(task.task_id)

            pipe.watch(key)

            if pipe.exists(key):
                raise ValueError(f"Task {task.task_id} already exists")

            pipe.multi()

            pipe.xadd(TASK_STREAM, task.to_dict())

            self.tracker.set_status(
                task, "queued", pipe=pipe
            )

            results = pipe.execute()

        return results[0]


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