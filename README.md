# pylog-shipper

A tiny HTTP log shipper written in Python. Batches records, retries on transient
failures, and shuts down gracefully.

## Why
Most log shippers are huge. This one is small enough to read in 5 minutes and
useful enough for side projects, IoT devices, and dev/test pipelines.

## Install
```bash
pip install pylog-shipper
```

## CLI
Stream newline-delimited JSON or plain text to the CLI:
```bash
echo "hello world" | pylog-shipper --url http://localhost:8000/logs
echo '{"level":"ERROR","message":"boom","user":"alice"}' | pylog-shipper --url http://localhost:8000/logs
```

## Library
```python
from pylog_shipper import HTTPShipper, LogRecord
import time

shipper = HTTPShipper(url="http://localhost:8000/logs", batch_size=50, flush_interval=2.0)
shipper.start()
shipper.enqueue(LogRecord(timestamp=time.time(), level="INFO", message="hi"))
shipper.stop()
```

## License
MIT
