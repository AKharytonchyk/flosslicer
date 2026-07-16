"""Pipeline runner skeleton (Constitution Principles I & VIII).

Composes stages in the fixed order with the stage cache, records per-stage timing,
and exposes draft/full modes. Stages register themselves as they are implemented;
calling an unregistered stage raises a clear error. Only stages whose cache key
changed recompute, which is what makes color tuning instant.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from .cache import StageCache

# The fixed, ordered pipeline. `enrich` is optional / capability-gated.
STAGE_ORDER: tuple[str, ...] = (
    "enrich",
    "preprocess",
    "palette",
    "segment",
    "vectorize",
    "direction",
    "stitch",
    "order",
    "export",
)

StageFn = Callable[..., Any]
_REGISTRY: dict[str, StageFn] = {}


def register_stage(name: str) -> Callable[[StageFn], StageFn]:
    if name not in STAGE_ORDER:
        raise ValueError(f"unknown stage: {name!r}")

    def deco(fn: StageFn) -> StageFn:
        _REGISTRY[name] = fn
        return fn

    return deco


def is_registered(name: str) -> bool:
    return name in _REGISTRY


def get_stage(name: str) -> StageFn:
    if name not in _REGISTRY:
        raise NotImplementedError(f"stage {name!r} is not implemented yet")
    return _REGISTRY[name]


@dataclass
class RunReport:
    timings_ms: dict[str, float] = field(default_factory=dict)
    from_cache: dict[str, bool] = field(default_factory=dict)

    def record(self, stage: str, ms: float, cached: bool) -> None:
        self.timings_ms[stage] = ms
        self.from_cache[stage] = cached


class Runner:
    """Composes registered stages with the cache and timing."""

    def __init__(self, cache: StageCache | None = None) -> None:
        self.cache = cache or StageCache()

    def run_stage(self, name: str, *args: Any, **kwargs: Any) -> Any:
        fn = get_stage(name)
        return fn(*args, **kwargs)

    def timed(self, name: str, report: RunReport, fn: Callable[[], Any]) -> Any:
        start = time.perf_counter()
        result = fn()
        report.record(name, (time.perf_counter() - start) * 1000.0, cached=False)
        return result
