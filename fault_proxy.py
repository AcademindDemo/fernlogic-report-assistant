import http.client
import itertools
import json
import sys
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

API = "api.anthropic.com"
PORT = 8787
LOG_DIR = Path("proxy-log")
CUT_AFTER_TEXT_DELTAS = 8

ERRORS = {
    "429": (429, "rate_limit_error", "Number of request tokens has exceeded your per-minute rate limit", {"retry-after": "3"}),
    "529": (529, "overloaded_error", "Overloaded", {}),
}
SKIPPED_HEADERS = {"host", "connection", "content-length", "accept-encoding", "transfer-encoding"}

faults = iter(sys.argv[1:])
numbers = itertools.count(1)


def log(number, text):
    print(f"{datetime.now():%H:%M:%S.%f}"[:-3], f"#{number}", text, flush=True)


class FaultProxy(BaseHTTPRequestHandler):
    def do_GET(self):
        self.handle_request()

    def do_POST(self):
        self.handle_request()

    def do_DELETE(self):
        self.handle_request()

    def log_message(self, format, *args):
        pass

    def handle_request(self):
        number = next(numbers)
        body = self.rfile.read(int(self.headers.get("content-length", 0)))
        (LOG_DIR / f"{number}.request").write_bytes(body)
        fault = next(faults, "pass")
        request = f"{self.command} {self.path} ({len(body):,} bytes)"
        if fault in ERRORS:
            self.inject(number, request, *ERRORS[fault])
        else:
            self.forward(number, request, body, cut=fault == "cut")

    def inject(self, number, request, status, error_type, message, headers):
        request_id = f"injected_{number}"
        body = json.dumps({"type": "error", "error": {"type": error_type, "message": message}, "request_id": request_id}).encode()
        self.send_response_only(status)
        self.send_header("content-type", "application/json")
        self.send_header("request-id", request_id)
        for name, value in headers.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)
        (LOG_DIR / f"{number}.response").write_bytes(body)
        log(number, f"{request} -> INJECTED {status} {error_type}")

    def forward(self, number, request, body, cut):
        upstream = http.client.HTTPSConnection(API, timeout=120)
        headers = {name: value for name, value in self.headers.items() if name.lower() not in SKIPPED_HEADERS}
        upstream.request(self.command, self.path, body, headers)
        response = upstream.getresponse()
        self.send_response_only(response.status)
        for name, value in response.getheaders():
            if name.lower() not in SKIPPED_HEADERS:
                self.send_header(name, value)
        self.end_headers()
        request_id = response.getheader("request-id")
        received = b""
        text_deltas = 0
        outcome = f"{request} -> api {response.status} request-id {request_id}"
        try:
            for line in response:
                received += line
                if cut and line.startswith(b"data: ") and b'"text_delta"' in line:
                    text_deltas += 1
                self.wfile.write(line)
                self.wfile.flush()
                if cut and text_deltas == CUT_AFTER_TEXT_DELTAS and line == b"\n":
                    self.wfile.write(b'event: error\ndata: {"type": "error", "error": {"type": "overloaded_error", "message": "Overloaded"}}\n\n')
                    outcome += f", then INJECTED overloaded_error event after {text_deltas} text deltas"
                    break
        except BrokenPipeError:
            outcome += ", client closed the connection"
        upstream.close()
        (LOG_DIR / f"{number}.response").write_bytes(received)
        log(number, outcome)


LOG_DIR.mkdir(exist_ok=True)
log(0, f"fault proxy on http://localhost:{PORT}, faults: {' '.join(sys.argv[1:]) or 'none'}")
ThreadingHTTPServer(("localhost", PORT), FaultProxy).serve_forever()
