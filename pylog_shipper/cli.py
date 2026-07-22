"""Command-line entry point for pylog-shipper."""
from __future__ import annotations

import argparse
import json
import sys
import time

from .shipper import HTTPShipper, LogRecord


def _parse_record(line: str, format_mode: str = "auto") -> LogRecord | None:
    line = line.strip()
    if not line:
        return None
    if format_mode == "text":
        return LogRecord(timestamp=time.time(), level="INFO", message=line)
    if format_mode == "json":
        if not line.startswith("{"):
            return None
        try:
            data = json.loads(line)
            return LogRecord(
                timestamp=float(data.get("ts", time.time())),
                level=str(data.get("level", "INFO")),
                message=str(data.get("message", "")),
                extra={k: v for k, v in data.items() if k not in {"ts", "level", "message"}},
            )
        except (ValueError, TypeError):
            return None
    # auto mode
    if line.startswith("{"):
        try:
            data = json.loads(line)
            return LogRecord(
                timestamp=float(data.get("ts", time.time())),
                level=str(data.get("level", "INFO")),
                message=str(data.get("message", "")),
                extra={k: v for k, v in data.items() if k not in {"ts", "level", "message"}},
            )
        except (ValueError, TypeError):
            return None
    return LogRecord(timestamp=time.time(), level="INFO", message=line)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="pylog-shipper")
    parser.add_argument("--url", required=True, help="HTTP endpoint to POST records to")
    parser.add_argument("--format", choices=["auto", "json", "text"], default="auto", help="Log input format mode")
    parser.add_argument("--batch-size", type=int, default=50)
    parser.add_argument("--flush-interval", type=float, default=2.0)
    parser.add_argument("--max-retries", type=int, default=3)
    args = parser.parse_args(argv)

    shipper = HTTPShipper(
        url=args.url,
        batch_size=args.batch_size,
        flush_interval=args.flush_interval,
        max_retries=args.max_retries,
    )
    shipper.start()
    try:
        for line in sys.stdin:
            rec = _parse_record(line, format_mode=args.format)
            if rec is not None:
                shipper.enqueue(rec)
    except KeyboardInterrupt:
        pass
    finally:
        shipper.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
