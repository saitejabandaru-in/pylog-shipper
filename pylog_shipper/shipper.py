"""Core shipper with batching, backoff, and graceful shutdown."""
from __future__ import annotations

import json
import logging
import queue
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Iterable

log = logging.getLogger("pylog_shipper")


@dataclass
class LogRecord:
    """A single log entry to ship."""
    timestamp: float
    level: str
    message: str
    extra: dict = field(default_factory=dict)

    def to_json(self) -> str:
        return json.dumps(
            {"ts": self.timestamp, "level": self.level, "message": self.message, **self.extra},
            separators=(",", ":"),
        )


class HTTPShipper:
    """Background shipper that batches records and POSTs them to a URL.

    Parameters
    ----------
    url: Endpoint that accepts a JSON array of records.
    batch_size: Records per POST.
    flush_interval: Max seconds between flushes.
    max_retries: Retries per batch on transient HTTP failures.
    """

    def __init__(
        self,
        url: str,
        batch_size: int = 50,
        flush_interval: float = 2.0,
        max_retries: int = 3,
    ) -> None:
        if not url:
            raise ValueError("url is required")
        if batch_size < 1:
            raise ValueError("batch_size must be >= 1")
        if flush_interval <= 0:
            raise ValueError("flush_interval must be > 0")

        self.url = url
        self.batch_size = batch_size
        self.flush_interval = flush_interval
        self.max_retries = max_retries

        self._queue: queue.Queue[LogRecord] = queue.Queue(maxsize=10000)
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="pylog-shipper", daemon=True)
        self._shipped = 0
        self._failed = 0
        self._dropped = 0

    @property
    def shipped(self) -> int:
        return self._shipped

    @property
    def failed(self) -> int:
        return self._failed

    @property
    def dropped(self) -> int:
        return self._dropped

    def start(self) -> None:
        if not self._thread.is_alive():
            self._thread.start()

    def enqueue(self, record: LogRecord) -> None:
        try:
            self._queue.put_nowait(record)
        except queue.Full:
            self._dropped += 1
            self._failed += 1
            if self._dropped == 1 or self._dropped % 1000 == 0:
                log.warning("pylog-shipper queue full, dropping record (total dropped: %d)", self._dropped)

    def enqueue_many(self, records: Iterable[LogRecord]) -> None:
        for r in records:
            self.enqueue(r)

    def stop(self, timeout: float = 5.0) -> None:
        """Stop the shipper and flush the remaining queue."""
        self._stop.set()
        if self._thread.is_alive():
            self._thread.join(timeout=timeout)

    def _drain_batch(self) -> list[LogRecord]:
        batch: list[LogRecord] = []
        try:
            while len(batch) < self.batch_size:
                batch.append(self._queue.get_nowait())
        except queue.Empty:
            pass
        return batch

    def _post(self, batch: list[LogRecord]) -> bool:
        payload = "[" + ",".join(r.to_json() for r in batch) + "]"
        body = payload.encode("utf-8")
        last_err: Exception | None = None
        for attempt in range(1, self.max_retries + 1):
            try:
                req = urllib.request.Request(
                    self.url,
                    data=body,
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=10) as resp:
                    if 200 <= resp.status < 300:
                        return True
                    last_err = RuntimeError(f"HTTP {resp.status}")
            except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError) as exc:
                last_err = exc
            time.sleep(min(2 ** (attempt - 1), 5))
        if last_err:
            log.error("pylog-shipper POST failed after %d attempts: %s", self.max_retries, last_err)
        return False

    def _run(self) -> None:
        while not self._stop.is_set():
            batch = self._drain_batch()
            if batch:
                if self._post(batch):
                    self._shipped += len(batch)
                else:
                    self._failed += len(batch)
            self._stop.wait(self.flush_interval)
        # final flush on shutdown
        while True:
            batch = self._drain_batch()
            if not batch:
                break
            if self._post(batch):
                self._shipped += len(batch)
            else:
                self._failed += len(batch)
