FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

WORKDIR /app

COPY pyproject.toml /app/pyproject.toml
RUN uv sync --no-dev

COPY run_benchmark.py /app/run_benchmark.py

CMD ["uv", "run", "python", "/app/run_benchmark.py"]
