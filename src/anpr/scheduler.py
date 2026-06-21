"""Tiny stdlib background scheduler (no external dependency).

Runs registered jobs on fixed intervals in daemon threads with clean start/stop.
Each job's exceptions are swallowed so one failing run never kills the schedule
(research/PITFALLS.md #10). Used for the log uploader + retention purge; jobs run
off the recognition path.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass
from typing import Callable


@dataclass
class _Job:
    name: str
    fn: Callable[[], None]
    interval_seconds: float


class PeriodicScheduler:
    def __init__(self) -> None:
        self._jobs: list[_Job] = []
        self._stop = threading.Event()
        self._threads: list[threading.Thread] = []

    def register(self, name: str, fn: Callable[[], None], interval_seconds: float) -> None:
        self._jobs.append(_Job(name, fn, interval_seconds))

    def start(self) -> "PeriodicScheduler":
        self._stop.clear()
        for job in self._jobs:
            t = threading.Thread(target=self._run, args=(job,), name=f"sched-{job.name}", daemon=True)
            t.start()
            self._threads.append(t)
        return self

    def stop(self) -> None:
        self._stop.set()
        for t in self._threads:
            t.join(timeout=2.0)
        self._threads.clear()

    def _run(self, job: _Job) -> None:
        # wait the interval, then run — so stop() during the wait exits promptly
        while not self._stop.wait(job.interval_seconds):
            try:
                job.fn()
            except Exception:
                # a failed run must never kill the scheduler
                pass
