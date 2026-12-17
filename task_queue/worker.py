import redis
import socket
import os

from task_queue.config import (
    REDIS_URL,
    TASK_STREAM,
    CONSUMER_GROUP,
)
from task_queue.models import Task
from task_queue.handlers import execute_task


class TaskWorker:
    def __init__(self):
        self.client = redis.Redis.from_url(
            REDIS_URL,
            decode_responses=True,
            socket_timeout=10,
            socket_connect_timeout=5,
        )

        self.consumer_name = f"{socket.gethostname()}-{os.getpid()}"

        self.create_group()

    def create_group(self):
        try:
            self.client.xgroup_create(
                TASK_STREAM,
                CONSUMER_GROUP,
                id="0",
                mkstream=True,
            )
        except redis.ResponseError as error:
            if "BUSYGROUP" not in str(error):
                raise

    def process_task(self, entry_id: str, data: dict):
        try:
            task = Task.from_dict(data)

            print(f"Processing {task.task_type}: {task.task_id}")

            execute_task(task.task_type, task.payload)

            self.client.xack(
                TASK_STREAM, CONSUMER_GROUP, entry_id
            )

            print(f"Completed {task.task_id}")

        except Exception as error:
            print(f"Task {entry_id} failed: {error}")

    def run(self):
        print(f"Worker started: {self.consumer_name}")

        while True:
            messages = self.client.xreadgroup(
                groupname=CONSUMER_GROUP,
                consumername=self.consumer_name,
                streams={TASK_STREAM: ">"},
                count=1,
                block=5000,
            )

            for stream, entries in messages:
                for entry_id, data in entries:
                    self.process_task(entry_id, data)


if __name__ == "__main__":
    worker = TaskWorker()

    try:
        worker.run()
    except KeyboardInterrupt:
        print("Worker stopped")