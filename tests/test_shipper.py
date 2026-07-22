from __future__ import annotations

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse

import pytest

from pylog_shipper.shipper import HTTPShipper, LogRecord


class _Recorder(BaseHTTPRequestHandler):
    received: list[str] = []
    lock = threading.Lock()
    fail_first = 0  # fail this many requests then accept

    def do_POST(self):  # noqa: N802
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length).decode("utf-8")
        with _Recorder.lock:
            if _Recorder.fail_first > 0:
                _Recorder.fail_first -= 1
                self.send_response(503)
                self.end_headers()
                return
            _Recorder.received.append(body)
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, format, *args):  # silence stderr
        return


@pytest.fixture(autouse=True)
def _reset_recorder():
    with _Recorder.lock:
        _Recorder.received = []
        _Recorder.fail_first = 0
    yield


def _start_server() -> tuple[HTTPServer, str]:
    server = HTTPServer(("127.0.0.1", 0), _Recorder)
    host, port = server.server_address
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, f"http://{host}:{port}/logs"


def test_enqueue_and_ship_batches_records():
    server, url = _start_server()
    try:
        shipper = HTTPShipper(url=url, batch_size=3, flush_interval=0.5, max_retries=1)
        shipper.start()
        for i in range(5):
            shipper.enqueue(LogRecord(timestamp=time.time(), level="INFO", message=f"m{i}"))
        time.sleep(2.0)
        shipper.stop(timeout=2.0)

        assert shipper.shipped == 5
        assert shipper.failed == 0
        # Each POST body is a JSON array; parse them independently then flatten.
        decoded = []
        for body in _Recorder.received:
            decoded.extend(json.loads(body))
        messages = [r["message"] for r in decoded]
        assert messages == ["m0", "m1", "m2", "m3", "m4"]
    finally:
        server.shutdown()


def test_validation_rejects_bad_url_or_intervals():
    with pytest.raises(ValueError):
        HTTPShipper(url="", batch_size=10, flush_interval=1.0, max_retries=1)
    with pytest.raises(ValueError):
        HTTPShipper(url="http://x/", batch_size=0, flush_interval=1.0, max_retries=1)
    with pytest.raises(ValueError):
        HTTPShipper(url="http://x/", batch_size=10, flush_interval=0, max_retries=1)


def test_retry_recovers_from_transient_failures():
    server, url = _start_server()
    try:
        with _Recorder.lock:
            _Recorder.fail_first = 2  # first 2 POSTs return 503
        shipper = HTTPShipper(url=url, batch_size=2, flush_interval=0.5, max_retries=4)
        shipper.start()
        shipper.enqueue(LogRecord(timestamp=time.time(), level="INFO", message="retry-me"))
        time.sleep(6.0)
        shipper.stop(timeout=2.0)
        assert shipper.shipped >= 1
        assert shipper.failed == 0
    finally:
        server.shutdown()
