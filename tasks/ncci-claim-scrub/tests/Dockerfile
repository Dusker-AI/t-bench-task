FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1

# Same runtime as the agent image: the editor must run on the standard library and pandas 2.2.3.
RUN pip install --no-cache-dir pandas==2.2.3 \
    && useradd --create-home --shell /usr/sbin/nologin runner

# Separate-mode verifier: Harbor uploads only the declared artifact (/app/editor).
# Expected decisions and the hidden batches stay unreadable to the editor, which runs as `runner`.
COPY . /tests/
RUN chmod +x /tests/test.sh && chmod -R go-rwx /tests \
    && mkdir -p /app /logs/verifier
