"""Loopback-only read-only dashboard. No file browser or write endpoints."""
from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from .store import Store


def make_server(state_path, *, host="127.0.0.1", port=8765):
    if host != "127.0.0.1":
        raise ValueError("Dashboard must bind to 127.0.0.1; use an authorized SSH tunnel for access")
    state_path = Path(state_path).resolve()
    if not state_path.is_file():
        raise ValueError("Initialize the research state before starting the dashboard")
    page = Path(__file__).parent / "static" / "index.html"

    class Handler(BaseHTTPRequestHandler):
        server_version = "LiveVisionLab"

        def log_message(self, *_):
            pass

        def _send(self, status, content, mime="application/json; charset=utf-8"):
            body = content if isinstance(content, bytes) else json.dumps(content, ensure_ascii=False,
                                                                         allow_nan=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; object-src 'none'; frame-ancestors 'none'")
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def do_GET(self):
            host_header = self.headers.get("Host", "").split(":", 1)[0].lower()
            if host_header not in {"127.0.0.1", "localhost"}:
                self._send(403, {"error": "loopback host required"})
                return
            path = urlsplit(self.path).path
            if path in {"/", "/index.html"}:
                self._send(200, page.read_bytes(), "text/html; charset=utf-8")
            elif path == "/cardlab":
                self._send(200, (page.parent / "cardlab.html").read_bytes(), "text/html; charset=utf-8")
            elif path == "/api/state":
                connection = Store(state_path, read_only=True)
                try:
                    state = connection.snapshot()
                finally:
                    connection.close()
                self._send(200, state)
            elif path == "/health":
                self._send(200, {"ok": True, "mode": "read_only", "bind": "127.0.0.1"})
            else:
                self._send(404, {"error": "not found"})

        def do_HEAD(self):
            self.do_GET()

        def do_POST(self):
            self._send(405, {"error": "read-only API"})

        do_PUT = do_POST
        do_PATCH = do_POST
        do_DELETE = do_POST

    server = ThreadingHTTPServer((host, port), Handler)
    server.daemon_threads = True
    return server


def serve(state_path, *, host="127.0.0.1", port=8765):
    server = make_server(state_path, host=host, port=port)
    try:
        server.serve_forever(poll_interval=0.25)
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
