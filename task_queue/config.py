import os

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

TASK_STREAM = "platform:tasks"
CONSUMER_GROUP = "platform:workers"
DEAD_LETTER_STREAM = "platform:dead-letter"

MAX_RETRIES = 3

CLAIM_IDLE_MS = 10000