import redis
import socket
import os

from task_queue.config import (
    REDIS_URL,
    TASK_STREAM,
    CONSUMER_GROUP,
    CLAIM_IDLE_MS,
    MAX_RETRIES,
    DEAD_LETTER_STREAM,
)
from task_queue.models import Task
from task_queue.handlers import execute_task
from task_queue.tracker import TaskTracker


class TaskWorker:
    def __init__(self):
        self.client = redis.Redis.from_url(
            REDIS_URL,
            decode_responses=True,
            socket_timeout=10,
            socket_connect_timeout=5,
        )
        self.tracker = TaskTracker(self.client)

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

        except (KeyError, ValueError, TypeError) as error:
            with self.client.pipeline(transaction=True) as pipe:
                pipe.xadd(
                    DEAD_LETTER_STREAM,
                    {**data, "error": str(error)},
                )
                pipe.xack(TASK_STREAM, CONSUMER_GROUP, entry_id)
                pipe.execute()

            print(f"Invalid task {entry_id} moved to dead-letter queue")
            return

        if self.tracker.is_finished(task.task_id):
            self.client.xack(
                TASK_STREAM, CONSUMER_GROUP, entry_id
            )

            print(f"Skipping finished task: {task.task_id}")
            return

        self.tracker.set_status(
            task,
            "running",
            worker=self.consumer_name,
        )

        print(f"Processing {task.task_type}: {task.task_id}")

        try:
            execute_task(task.task_type, task.payload)

        except Exception as error:
            print(f"Task {task.task_id} failed: {error}")
            self.handle_failure(entry_id, task, error)
            return

        with self.client.pipeline(transaction=True) as pipe:

            self.tracker.set_status(
                task,
                "completed",
                worker=self.consumer_name,
                pipe=pipe,
            )

            pipe.xack(TASK_STREAM, CONSUMER_GROUP, entry_id)

            pipe.execute()

        print(f"Completed {task.task_id}")

    def run(self):
        print(f"Worker started: {self.consumer_name}")

        while True:
            self.recover_tasks()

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

    def recover_tasks(self):
        cursor = "0-0"

        while True:
            cursor, entries, deleted_ids = self.client.xautoclaim(
                name=TASK_STREAM,
                groupname=CONSUMER_GROUP,
                consumername=self.consumer_name,
                min_idle_time=CLAIM_IDLE_MS,
                start_id=cursor,
                count=1,
            )

            for entry_id, data in entries:
                print(f"Recovered pending task: {entry_id}")
                self.process_task(entry_id, data)

            if cursor == "0-0":
                break
    def handle_failure(self, entry_id: str, task: Task, error: Exception):
        with self.client.pipeline(transaction=True) as pipe:

            if task.attempts < MAX_RETRIES:
                task.attempts += 1

                pipe.xadd(TASK_STREAM, task.to_dict())

                self.tracker.set_status(
                    task,
                    "retrying",
                    worker=self.consumer_name,
                    error=str(error),
                    pipe=pipe,
                )

                print(
                    f"Retrying {task.task_id}: "
                    f"{task.attempts}/{MAX_RETRIES}"
                )

            else:
                data = task.to_dict()
                data["error"] = str(error)

                pipe.xadd(DEAD_LETTER_STREAM, data)

                self.tracker.set_status(
                    task,
                    "failed",
                    worker=self.consumer_name,
                    error=str(error),
                    pipe=pipe,
                )

                print(f"Task {task.task_id} moved to dead-letter queue")

            pipe.xack(TASK_STREAM, CONSUMER_GROUP, entry_id)

            pipe.execute()


if __name__ == "__main__":
    worker = TaskWorker()

    try:
        worker.run()
    except KeyboardInterrupt:
        print("Worker stopped")