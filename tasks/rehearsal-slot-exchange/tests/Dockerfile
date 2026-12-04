FROM python:3.12-slim-bookworm AS planner-runtime
RUN pip install --no-cache-dir pandas==2.2.3

FROM planner-runtime
COPY --from=planner-runtime / /opt/rehearsal-runner/
RUN useradd --create-home --shell /usr/sbin/nologin runner
COPY . /tests/
RUN chmod +x /tests/test.sh && chmod -R go-rwx /tests \
    && mkdir -p /app /logs/verifier
