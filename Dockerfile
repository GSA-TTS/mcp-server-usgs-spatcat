# syntax=docker/dockerfile:1
# Spatial Data Catalog server: Streamable HTTP at :8080/mcp, health at /health.
# PORT selects HTTP through the existing app.py transport precedence.
# Configure authentication and gateway controls before remote exposure.

FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PATH="/app/.venv/bin:${PATH}"
ENV PORT=8080

WORKDIR /app

# Pin uv to the version used for local verification.
COPY --from=ghcr.io/astral-sh/uv:0.13.4 /uv /usr/local/bin/uv

# Install dependencies first for better layer caching.
# Install runtime dependencies from the lock without resolving new versions.
COPY pyproject.toml uv.lock README.md LICENSE ./
RUN uv sync --locked --no-dev --no-install-project \
    --python /usr/local/bin/python --no-managed-python

COPY src ./src
COPY skills ./skills
# Install the project as a wheel so served skills load from package data.
RUN uv sync --locked --no-dev --no-editable \
    --python /usr/local/bin/python --no-managed-python

EXPOSE 8080

# PORT=8080 (set above) makes app.py run HTTP on that port automatically.
CMD ["python", "-m", "spatcat_mcp.app"]
