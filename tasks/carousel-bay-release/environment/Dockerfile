FROM python:3.12-slim-bookworm

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONDONTWRITEBYTECODE=1

RUN apt-get update && apt-get install -y --no-install-recommends \
      ca-certificates curl git procps \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir pandas==2.2.3 pillow==11.3.0

WORKDIR /app
COPY data /app/data
COPY materials /app/materials
COPY planner /app/planner
RUN mkdir -p /app/output && chmod -R a+rwX /app
