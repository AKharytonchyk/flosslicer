"""Content-addressed stage cache (Constitution Principles I & VIII).

Each stage's cache key is a stable hash of (upstream input hashes + the config
fields it reads + a stage version). Changing `target_colors` invalidates the
palette stage and everything downstream; changing size/thread changes
`DerivedParams` and invalidates from preprocess down. Content addressing keeps the
cache correct across process restarts and backs project regeneration.
"""

from __future__ import annotations

import hashlib
import json
import pickle
from pathlib import Path
from typing import Any

import numpy as np
from pydantic import BaseModel


def _canonical(obj: Any) -> Any:
    """Convert an object into a stable, JSON-serializable, order-independent form."""
    if isinstance(obj, BaseModel):
        return _canonical(obj.model_dump(mode="json"))
    if isinstance(obj, np.ndarray):
        return {
            "__ndarray__": True,
            "dtype": str(obj.dtype),
            "shape": list(obj.shape),
            "sha": hashlib.blake2b(np.ascontiguousarray(obj).tobytes(), digest_size=16).hexdigest(),
        }
    if isinstance(obj, dict):
        return {str(k): _canonical(obj[k]) for k in sorted(obj, key=str)}
    if isinstance(obj, (list, tuple)):
        return [_canonical(v) for v in obj]
    if isinstance(obj, (str, int, float, bool)) or obj is None:
        return obj
    return {"__repr__": repr(obj)}


def hash_obj(obj: Any) -> str:
    """A stable content hash for arrays, pydantic models, and plain data."""
    blob = json.dumps(_canonical(obj), sort_keys=True, separators=(",", ":"))
    return hashlib.blake2b(blob.encode("utf-8"), digest_size=20).hexdigest()


def stage_key(stage: str, version: int, inputs: list[str], config_fields: dict[str, Any]) -> str:
    """Compute the cache key for a stage invocation.

    `inputs` are hashes of upstream artifacts; `config_fields` are ONLY the config
    fields this stage reads (this selectivity is what scopes invalidation).
    """
    payload = {
        "stage": stage,
        "version": version,
        "inputs": list(inputs),
        "config": _canonical(config_fields),
    }
    return hash_obj(payload)


class StageCache:
    """Disk-backed store keyed by content hash, with an in-memory layer."""

    def __init__(self, root: str | Path | None = None) -> None:
        self.root = Path(root) if root is not None else None
        if self.root is not None:
            self.root.mkdir(parents=True, exist_ok=True)
        self._mem: dict[str, Any] = {}

    def _path(self, key: str) -> Path | None:
        return None if self.root is None else self.root / f"{key}.pkl"

    def has(self, key: str) -> bool:
        if key in self._mem:
            return True
        p = self._path(key)
        return p is not None and p.exists()

    def get(self, key: str) -> Any:
        if key in self._mem:
            return self._mem[key]
        p = self._path(key)
        if p is not None and p.exists():
            with p.open("rb") as fh:
                value = pickle.load(fh)
            self._mem[key] = value
            return value
        raise KeyError(key)

    def put(self, key: str, value: Any) -> None:
        self._mem[key] = value
        p = self._path(key)
        if p is not None:
            with p.open("wb") as fh:
                pickle.dump(value, fh, protocol=pickle.HIGHEST_PROTOCOL)
