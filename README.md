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

## Record Schema
Each log record processed by `pylog-shipper` is serialized into a JSON object with the following fields:

```json
{
  "ts": 1774210000.0,
  "level": "ERROR",
  "message": "boom",
  "user": "alice",
  "service": "checkout-api"
}
```

### Fields
| Field | Type | Description |
| :--- | :--- | :--- |
| `ts` | `float` | Unix timestamp (in seconds). Defaults to current time if omitted. |
| `level` | `string` | Log severity level (e.g. `"INFO"`, `"WARNING"`, `"ERROR"`). Defaults to `"INFO"`. |
| `message` | `string` | Primary log message text. |
| *`extra`* | `any` | Any additional key-value pairs (e.g. `"user"`, `"service"`) are passed through dynamically into the record JSON. |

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
