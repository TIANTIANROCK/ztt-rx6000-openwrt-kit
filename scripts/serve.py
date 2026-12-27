"""Local HTTP file server for router wget and POST telemetry.

Serves files from <repo>/firmware, <repo>/tools and <repo>/.serve (runtime
generated split images), under /files/<name>. POST bodies are stored in
<repo>/received/ and never committed.

Usage:
    python scripts/serve.py [--ip <HOST_IP>] [--port 8000]
"""
import argparse
import http.server
import os
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RECV = os.path.join(ROOT, "received")
os.makedirs(RECV, exist_ok=True)


def source_dirs():
    return [
        os.path.join(ROOT, ".serve"),
        os.path.join(ROOT, "firmware"),
        os.path.join(ROOT, "tools"),
    ]


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        sys.stderr.write("[%s] %s\n" % (time.strftime("%H:%M:%S"), fmt % args))
        sys.stderr.flush()

    def do_GET(self):
        if self.path.startswith("/files/"):
            name = os.path.basename(self.path[7:])
            for d in source_dirs():
                p = os.path.join(d, name)
                if os.path.isfile(p):
                    data = open(p, "rb").read()
                    self.send_response(200)
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
                    return
        self.send_response(200)
        self.send_header("Content-Length", "2")
        self.end_headers()
        self.wfile.write(b"ok")

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(n)
        fn = os.path.join(RECV, "post_%d.bin" % int(time.time() * 1000))
        with open(fn, "wb") as f:
            f.write(body)
        sys.stderr.write("SAVED %s (%d bytes)\n" % (fn, len(body)))
        sys.stderr.flush()
        self.send_response(200)
        self.send_header("Content-Length", "2")
        self.end_headers()
        self.wfile.write(b"ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ip", default=common.SERVER_IP or "0.0.0.0")
    ap.add_argument("--port", type=int, default=common.SERVER_PORT)
    args = ap.parse_args()
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    srv = http.server.ThreadingHTTPServer((args.ip, args.port), Handler)
    sys.stderr.write("LISTEN http://%s:%d/files/\n" % (args.ip, args.port))
    sys.stderr.flush()
    srv.serve_forever()


if __name__ == "__main__":
    main()
