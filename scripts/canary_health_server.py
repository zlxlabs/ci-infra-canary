#!/usr/bin/env python3
"""Minimal deploy-probe HTTP server for the ci-infra-canary image.

GET /healthz -> 200 {"status":"ok"}. Every other path -> 404.
Listens on 0.0.0.0:${PORT:-8000}. Stdlib only, so the image build's
`uv sync` exists to exercise uv.lock rewriting, not to serve traffic.
"""

import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

_OK_BODY = b'{"status":"ok"}'


class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path == "/healthz":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(_OK_BODY)))
            self.end_headers()
            self.wfile.write(_OK_BODY)
            return
        self.send_response(404)
        self.send_header("Content-Length", "0")
        self.end_headers()


def main():
    port = int(os.environ.get("PORT", "8000"))
    server = ThreadingHTTPServer(("0.0.0.0", port), HealthHandler)
    server.serve_forever()


if __name__ == "__main__":
    main()
