FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1

# Same runtime as the agent image: the package must run on the standard library and pandas 2.2.3.
RUN pip install --no-cache-dir pandas==2.2.3 \
    && useradd --create-home --shell /usr/sbin/nologin runner

# Separate-mode verifier: Harbor uploads only the declared artifact (/app/carrierbill).
# Expected results and the hidden periods stay unreadable to the package, which runs as `runner`.
COPY . /tests/
RUN chmod +x /tests/test.sh && chmod -R go-rwx /tests \
    && mkdir -p /app /logs/verifier
