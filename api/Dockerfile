FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.13.16 /uv /bin/uv

WORKDIR /app

# Dependencies go first: Docker reuses this step when only our code changes.
# Compiling them here, once, makes the service start much faster.
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --compile-bytecode

COPY *.py ./

# Do not run the service as root.
USER nobody

# Render sets PORT. Locally it falls back to 8000.
CMD ["sh", "-c", "exec .venv/bin/uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}"]
