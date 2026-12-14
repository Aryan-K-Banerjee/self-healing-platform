import os
import socket

APP_VERSION = os.getenv("APP_VERSION", "1.0")
INSTANCE_ID = os.getenv("INSTANCE_ID", socket.gethostname())
ERROR_RATE = float(os.getenv("ERROR_RATE", 0.0))
LATENCY_MS = int(os.getenv("LATENCY_MS", 0))
CRASH_ON_STARTUP = os.getenv("CRASH_ON_STARTUP", "false").lower() == "true"
READY = os.getenv("READY", "true").lower() == "true"

if not 0.0 <= ERROR_RATE <= 1.0:
    raise ValueError("ERROR_RATE must be between 0 and 1")

if LATENCY_MS < 0:
    raise ValueError("LATENCY_MS must be non-negative")