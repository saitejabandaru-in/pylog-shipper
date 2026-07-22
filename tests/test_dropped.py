"""Unit test for HTTPShipper dropped property and queue overflow."""
import time
import queue
from pylog_shipper.shipper import HTTPShipper, LogRecord


def test_dropped_property_increments_on_queue_overflow():
    shipper = HTTPShipper(url="http://localhost:9999/logs", batch_size=5)
    # Manually shrink queue maxsize for testing overflow
    shipper._queue = queue.Queue(maxsize=3)

    rec = LogRecord(timestamp=time.time(), level="INFO", message="overflow-test")
    
    # Enqueue 3 items to fill queue
    for _ in range(3):
        shipper.enqueue(rec)
    assert shipper.dropped == 0

    # 4th item overflows queue
    shipper.enqueue(rec)
    assert shipper.dropped == 1

    # 5th item overflows queue again
    shipper.enqueue(rec)
    assert shipper.dropped == 2
