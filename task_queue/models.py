from dataclasses import dataclass, field
from uuid import uuid4
import time
import json


@dataclass
class Task:
    task_type: str
    payload: dict
    task_id: str = field(default_factory=lambda: str(uuid4()))
    created_at: float = field(default_factory=time.time)
    attempts: int = 0

    def to_dict(self) -> dict[str, str]:
        return {
            "task_id": self.task_id,
            "task_type": self.task_type,
            "payload": json.dumps(self.payload),
            "created_at": str(self.created_at),
            "attempts": str(self.attempts),
        }

    @classmethod
    def from_dict(cls, data: dict[str, str]) -> "Task":
        return cls(
            task_id=data["task_id"],
            task_type=data["task_type"],
            payload=json.loads(data["payload"]),
            created_at=float(data["created_at"]),
            attempts=int(data["attempts"]),
        )