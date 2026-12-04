FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1
RUN pip install --no-cache-dir pandas==2.2.3 pillow==11.3.0 \
    && useradd --create-home --shell /usr/sbin/nologin runner

COPY . /tests/
RUN chmod +x /tests/test.sh && chmod -R go-rwx /tests \
    && mkdir -p /app /logs/verifier
