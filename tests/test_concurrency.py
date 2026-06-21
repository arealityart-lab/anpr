"""Concurrency tests.

The bounded drop-oldest buffer + pool worker model are pure (no native deps) and
run in the sandbox. Supervisor wiring needs the full stack (engine→sqlalchemy)
and is the contract to run in a real environment.
"""

import threading
import time


def test_bounded_buffer_drops_oldest():
    from anpr.recognition.worker_pool import _BoundedDropOldest

    buf = _BoundedDropOldest(maxsize=2)
    assert buf.put("a") is False
    assert buf.put("b") is False
    # full -> dropping the oldest ("a")
    assert buf.put("c") is True
    assert buf.depth() == 2
    assert buf.dropped == 1
    assert buf.get() == "b"  # "a" was dropped
    assert buf.get() == "c"


def test_submit_never_blocks_and_drops_oldest():
    from anpr.recognition.worker_pool import RecognitionWorkerPool

    seen = []

    class StubRecognizer:
        def recognize(self, frame):
            return frame  # echo

    pool = RecognitionWorkerPool(
        recognizer_factory=lambda: StubRecognizer(),
        on_result=lambda cam, res: seen.append((cam, res)),
        num_workers=2,
        queue_maxsize=2,
    )
    # submit a burst WITHOUT workers running: must not block, depth capped at maxsize
    for i in range(5):
        pool.submit(f"frame{i}", "cam1")
    assert pool.queue_depth <= 2
    assert pool.dropped >= 1  # older frames dropped, not buffered unbounded


def test_pool_workers_process_and_callback():
    from anpr.recognition.worker_pool import RecognitionWorkerPool

    done = threading.Event()
    seen = []

    class StubRecognizer:
        def recognize(self, frame):
            return frame

    def on_result(cam, res):
        seen.append((cam, res))
        done.set()

    pool = RecognitionWorkerPool(lambda: StubRecognizer(), on_result, num_workers=1, queue_maxsize=2).start()
    pool.submit("hello", "cam1")
    done.wait(timeout=2.0)
    pool.stop()
    assert seen and seen[0][0] == "cam1"
