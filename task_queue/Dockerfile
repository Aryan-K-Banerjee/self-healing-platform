FROM python:3.13-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

COPY pyproject.toml uv.lock ./

RUN uv sync --locked --no-dev --no-install-project

COPY task_queue/ ./task_queue/

ENV PATH="/app/.venv/bin:$PATH"

ENV PYTHONUNBUFFERED=1

CMD ["python", "-m", "task_queue.worker"]