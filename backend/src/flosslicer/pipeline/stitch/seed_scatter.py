"""Seed / scatter fill: many short strokes for a grainy texture (e.g. sand)."""

from __future__ import annotations

import math

import numpy as np
from shapely.geometry import Polygon

from ...models.stitch import Stitch, StitchKind
from .constants import MAX_STITCH_MM, MIN_STITCH_MM
from .sampling import poisson_disk


def generate(
    poly: Polygon, w_mm: float, rng: np.random.Generator, thread_code: str
) -> list[Stitch]:
    radius = max(MIN_STITCH_MM, 2.5 * w_mm)
    stroke = max(MIN_STITCH_MM, min(MAX_STITCH_MM, 2.5 * w_mm))
    stitches: list[Stitch] = []
    for cx, cy in poisson_disk(poly, radius, rng):
        ang = float(rng.uniform(0, math.pi))
        half = stroke / 2.0
        a = (cx - half * math.cos(ang), cy - half * math.sin(ang))
        b = (cx + half * math.cos(ang), cy + half * math.sin(ang))
        stitches.append(Stitch(kind=StitchKind.seed, points=(a, b), thread_code=thread_code))
    return stitches
