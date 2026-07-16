"""Single-seed RNG factory (Constitution Principle V).

One integer seed on RunConfig drives ALL randomness. Each stochastic step draws a
Generator from a substream derived deterministically from (seed, a stable stage
name), so stages are independent yet fully reproducible.
"""

from __future__ import annotations

import hashlib

import numpy as np

_MASK32 = 0xFFFFFFFF


def _name_entropy(name: str) -> tuple[int, int]:
    digest = hashlib.blake2b(name.encode("utf-8"), digest_size=8).digest()
    h = int.from_bytes(digest, "big")
    return (h & _MASK32, (h >> 32) & _MASK32)


def generator_for(seed: int, name: str) -> np.random.Generator:
    """A deterministic Generator for a named substream."""
    lo, hi = _name_entropy(name)
    ss = np.random.SeedSequence([int(seed) & _MASK32, lo, hi])
    return np.random.Generator(np.random.PCG64(ss))


class SeededRNG:
    """Bind a run's seed; hand out per-stage generators by name."""

    def __init__(self, seed: int) -> None:
        self.seed = int(seed)

    def for_stage(self, name: str) -> np.random.Generator:
        return generator_for(self.seed, name)
