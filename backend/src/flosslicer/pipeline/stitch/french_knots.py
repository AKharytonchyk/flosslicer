"""French knots: a field of dotted knots (e.g. sea foam)."""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon

from ...models.stitch import Stitch, StitchKind
from .constants import MIN_STITCH_MM
from .sampling import poisson_disk


def generate(
    poly: Polygon, w_mm: float, rng: np.random.Generator, thread_code: str
) -> list[Stitch]:
    radius = max(MIN_STITCH_MM, 3.0 * w_mm)  # knots need breathing room
    knots: list[Stitch] = []
    for cx, cy in poisson_disk(poly, radius, rng):
        knots.append(Stitch(kind=StitchKind.knot, points=((cx, cy),), thread_code=thread_code))
    return knots
