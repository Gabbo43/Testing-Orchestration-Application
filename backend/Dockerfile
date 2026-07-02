FROM python:3.12-slim

RUN pip install --no-cache-dir uv

WORKDIR /srv

COPY pyproject.toml ./
RUN uv sync --no-install-project

COPY . .
RUN uv sync

EXPOSE 8000

CMD ["sh", "-c", "uv run alembic upgrade head && uv run uvicorn opdvertex.main:app --host 0.0.0.0 --port 8000 --reload"]
