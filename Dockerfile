# uv 0.5.11 is intentional: this canary covers the old-uv build path.
# push_to_acr.sh rewrites uv.lock URLs in a temporary build copy.
# This file only copies that lock and syncs it frozen.
FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.5.11 /uv /usr/local/bin/uv

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-install-project

COPY scripts/canary_health_server.py scripts/canary_health_server.py

EXPOSE 8000

CMD ["python3", "scripts/canary_health_server.py"]
