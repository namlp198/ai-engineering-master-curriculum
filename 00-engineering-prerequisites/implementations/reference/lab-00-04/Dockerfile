# Build từ thư mục gốc của repo Workbench (nơi có pyproject.toml và uv.lock).
FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir uv && useradd --create-home --uid 10001 app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev
COPY core ./core
USER app
CMD [".venv/bin/python", "-c", "print('workbench v0.0')"]
