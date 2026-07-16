"""Satin-column fill: dense stitches spanning ACROSS a narrow shape.

Scan lines run perpendicular to the major axis; each crossing of the shape is one
satin stitch (split if wider than the max stitch length), zig-zagged row to row.
"""

from __future__ import annotations

import math

from shapely.geometry import Polygon

from ...models.stitch import Stitch, StitchKind
from ..direction import Shape
from .constants import MAX_STITCH_MM, MIN_STITCH_MM
from .scan import Point, scan_segments


def _dist(a: Point, b: Point) -> float:
    return math.hypot(b[0] - a[0], b[1] - a[1])


def _split(a: Point, b: Point, max_len: float) -> list[tuple[Point, Point]]:
    length = _dist(a, b)
    if length <= max_len:
        return [(a, b)]
    n = math.ceil(length / max_len)
    out = []
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        out.append((
            (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0),
            (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1),
        ))
    return out


def generate(poly: Polygon, shape: Shape, spacing_mm: float, thread_code: str) -> list[Stitch]:
    across = shape.angle_deg + 90.0  # scan lines cross the column
    stitches: list[Stitch] = []
    for row, p0, p1 in scan_segments(poly, across, spacing_mm):
        a, b = (p0, p1) if row % 2 == 0 else (p1, p0)  # zig-zag
        for s0, s1 in _split(a, b, MAX_STITCH_MM):
            if _dist(s0, s1) >= MIN_STITCH_MM:
                stitches.append(
                    Stitch(kind=StitchKind.satin, points=(s0, s1), thread_code=thread_code)
                )
    return stitches
