# syntax=docker/dockerfile:1
FROM python:3.12-slim

# Run as a non-root user: production containers should not run as root.
RUN useradd --create-home appuser
WORKDIR /app

COPY app/ ./app/

USER appuser
ARG APP_VERSION=dev
ENV APP_VERSION=${APP_VERSION}
ENV PORT=8080
EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/health')" || exit 1

CMD ["python", "app/main.py"]
