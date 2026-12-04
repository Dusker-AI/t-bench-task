FROM python:3.12-slim-bookworm

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONDONTWRITEBYTECODE=1

RUN apt-get update && apt-get install -y --no-install-recommends \
      ca-certificates curl git procps \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir pandas==2.2.3

WORKDIR /app
COPY data /app/data
COPY policy /app/policy
COPY agreements /app/agreements
COPY notes /app/notes
COPY master /app/master
COPY docs /app/docs
COPY disputes /app/disputes
COPY dedcheck /app/dedcheck
RUN mkdir -p /app/output && chmod -R a+rwX /app
