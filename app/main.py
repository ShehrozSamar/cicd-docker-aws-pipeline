"""Small demo web service used to demonstrate a CI/CD pipeline.

Standard library only, so the image stays tiny and there are no
dependencies to break. Endpoints:
  GET /        -> service info (JSON)
  GET /health  -> {"status": "ok"} for load balancer / container health checks
"""

import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer

SERVICE_NAME = os.environ.get("SERVICE_NAME", "cicd-demo-app")
VERSION = os.environ.get("APP_VERSION", "dev")


def health_payload():
    return {"status": "ok", "service": SERVICE_NAME, "version": VERSION}


def root_payload():
    return {
        "service": SERVICE_NAME,
        "version": VERSION,
        "message": "Built, tested and shipped by GitHub Actions.",
        "endpoints": ["/", "/health"],
    }


class Handler(BaseHTTPRequestHandler):
    def _send_json(self, payload, status=200):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/health":
            self._send_json(health_payload())
        elif self.path == "/":
            self._send_json(root_payload())
        else:
            self._send_json({"error": "not found", "path": self.path}, status=404)

    def log_message(self, format, *args):  # keep container logs clean
        pass


def main():
    port = int(os.environ.get("PORT", "8080"))
    server = HTTPServer(("0.0.0.0", port), Handler)
    print(f"{SERVICE_NAME} {VERSION} listening on :{port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
