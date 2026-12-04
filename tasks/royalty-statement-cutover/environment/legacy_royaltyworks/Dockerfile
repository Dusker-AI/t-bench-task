FROM python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1
WORKDIR /srv
COPY royaltyworks /srv/royaltyworks
COPY server.py /srv/server.py
EXPOSE 8080
CMD ["python3", "/srv/server.py"]
