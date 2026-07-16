"""Open-mesh / scribble fill: a stroked contour plus seeded straight chords between
boundary points at varied angles, with the area left open (the sketchy "vein leaf").
"""

from __future__ import annotations

import math

import numpy as np
from shapely.geometry import LineString, Polygon

from ...models.stitch import Stitch
from .constants import MIN_STITCH_MM
from .sampling import Pt, running_stitches


def _boundary_points(poly: Polygon, spacing: float) -> list[Pt]:
    ring = poly.exterior
    n = max(4, int(ring.length / max(spacing, 1e-6)))
    return [tuple(ring.interpolate(i / n, normalized=True).coords[0]) for i in range(n)]


def generate(
    poly: Polygon,
    w_mm: float,
    rng: np.random.Generator,
    thread_code: str,
    n_chords: int | None = None,
) -> list[Stitch]:
    stitches: list[Stitch] = list(running_stitches(list(poly.exterior.coords), thread_code))

    pts = _boundary_points(poly, spacing=max(2.0, 4.0 * w_mm))
    if len(pts) < 3:
        return stitches
    count = n_chords if n_chords is not None else max(4, len(pts))
    min_len = max(MIN_STITCH_MM, 6.0 * w_mm)

    for _ in range(count):
        i = int(rng.integers(len(pts)))
        j = int(rng.integers(len(pts)))
        if i == j:
            continue
        a, b = pts[i], pts[j]
        if math.hypot(b[0] - a[0], b[1] - a[1]) < min_len:
            continue
        chord = LineString([a, b])
        if not poly.buffer(1e-6).contains(chord.interpolate(0.5, normalized=True)):
            continue  # keep chords that stay inside
        stitches.extend(running_stitches([a, b], thread_code))
    return stitches
