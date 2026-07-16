"""In-process job store for async full-quality slices.

Single local user, so no broker or database is needed. A full slice runs as a
background job that reports progress; the draft slice path is synchronous.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from enum import StrEnum
from threading import Lock
from typing import Any


class JobStatus(StrEnum):
    queued = "queued"
    running = "running"
    done = "done"
    error = "error"


@dataclass
class Job:
    id: str
    status: JobStatus = JobStatus.queued
    progress: float = 0.0
    stage: str | None = None
    message: str | None = None
    result: Any = None


class JobStore:
    def __init__(self) -> None:
        self._jobs: dict[str, Job] = {}
        self._lock = Lock()

    def create(self) -> Job:
        job = Job(id=uuid.uuid4().hex)
        with self._lock:
            self._jobs[job.id] = job
        return job

    def get(self, job_id: str) -> Job | None:
        with self._lock:
            return self._jobs.get(job_id)

    def update(self, job_id: str, **fields: Any) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                return
            for key, value in fields.items():
                setattr(job, key, value)


store = JobStore()
