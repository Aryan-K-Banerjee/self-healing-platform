import pytest
from unittest.mock import Mock, MagicMock

from task_queue.models import Task
from task_queue.handlers import execute_task, HANDLERS
from task_queue.producer import TaskProducer
from task_queue.worker import TaskWorker
from task_queue.config import (
    TASK_STREAM,
    CONSUMER_GROUP,
    MAX_RETRIES,
    DEAD_LETTER_STREAM,
)


def create_worker():
    worker = TaskWorker.__new__(TaskWorker)
    worker.client = MagicMock()
    worker.tracker = Mock()
    worker.consumer_name = "test-worker"
    worker.tracker.is_finished.return_value = False
    return worker


def test_task_serialization():
    task = Task("diagnose", {"service": "faulty-app"})

    restored = Task.from_dict(task.to_dict())

    assert restored == task


def test_unique_task_ids():
    first = Task("diagnose", {})
    second = Task("diagnose", {})

    assert first.task_id != second.task_id


def test_handler_execution(monkeypatch):
    handler = Mock()
    monkeypatch.setitem(HANDLERS, "test_task", handler)

    payload = {"service": "stable-app"}

    execute_task("test_task", payload)

    handler.assert_called_once_with(payload)


def test_invalid_handler():
    with pytest.raises(ValueError):
        execute_task("invalid_task", {})


def test_successful_task(monkeypatch):
    worker = create_worker()
    handler = Mock()

    monkeypatch.setitem(HANDLERS, "test_task", handler)

    task = Task("test_task", {})
    worker.process_task("1-0", task.to_dict())

    pipe = worker.client.pipeline.return_value.__enter__.return_value

    handler.assert_called_once_with({})
    pipe.xack.assert_called_once_with(
        TASK_STREAM, CONSUMER_GROUP, "1-0"
    )
    pipe.execute.assert_called_once()


def test_task_retry():
    worker = create_worker()
    task = Task("invalid_task", {})

    worker.handle_failure(
        "1-0", task, ValueError("Test failure")
    )

    pipe = worker.client.pipeline.return_value.__enter__.return_value

    assert task.attempts == 1

    pipe.xadd.assert_called_once_with(
        TASK_STREAM, task.to_dict()
    )
    pipe.xack.assert_called_once_with(
        TASK_STREAM, CONSUMER_GROUP, "1-0"
    )
    pipe.execute.assert_called_once()


def test_dead_letter_queue():
    worker = create_worker()
    task = Task("invalid_task", {}, attempts=MAX_RETRIES)

    worker.handle_failure(
        "1-0", task, ValueError("Permanent failure")
    )

    pipe = worker.client.pipeline.return_value.__enter__.return_value

    expected = task.to_dict()
    expected["error"] = "Permanent failure"

    pipe.xadd.assert_called_once_with(
        DEAD_LETTER_STREAM, expected
    )
    pipe.xack.assert_called_once_with(
        TASK_STREAM, CONSUMER_GROUP, "1-0"
    )
    pipe.execute.assert_called_once()


def test_finished_task_is_skipped(monkeypatch):
    worker = create_worker()
    worker.tracker.is_finished.return_value = True

    handler = Mock()
    monkeypatch.setitem(HANDLERS, "test_task", handler)

    task = Task("test_task", {})
    worker.process_task("1-0", task.to_dict())

    handler.assert_not_called()

    worker.client.xack.assert_called_once_with(
        TASK_STREAM, CONSUMER_GROUP, "1-0"
    )


def test_duplicate_submission():
    producer = TaskProducer.__new__(TaskProducer)
    producer.client = MagicMock()
    producer.tracker = Mock()

    pipe = producer.client.pipeline.return_value.__enter__.return_value
    pipe.exists.return_value = True

    task = Task("diagnose", {})

    with pytest.raises(ValueError):
        producer.submit(task)

    pipe.xadd.assert_not_called()