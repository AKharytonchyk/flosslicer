"""Seeded sampling + line helpers shared by the fill-style generators.

Bridson Poisson-disk sampling (deterministic under the run seed) gives the even,
hand-placed look for seed/scatter and French-knot fields. `running_stitches` breaks a
polyline into stitches obeying the max length (running/back stitch).
"""

from __future__ import annotations

import math

import numpy as np
from shapely.geometry import Point, Polygon

from ...models.stitch import Stitch, StitchKind
from .constants import MAX_STITCH_MM, MIN_STITCH_MM

Pt = tuple[float, float]


def _rand_in_poly(poly: Polygon, rng: np.random.Generator, tries: int = 60) -> Pt | None:
    minx, miny, maxx, maxy = poly.bounds
    for _ in range(tries):
        p = (float(rng.uniform(minx, maxx)), float(rng.uniform(miny, maxy)))
        if poly.contains(Point(p)):
            return p
    return None


def poisson_disk(poly: Polygon, radius: float, rng: np.random.Generator, k: int = 24) -> list[Pt]:
    """Blue-noise points at least `radius` apart, inside the polygon."""
    minx, miny, maxx, maxy = poly.bounds
    if radius <= 0 or poly.area <= 0:
        return []
    cell = radius / math.sqrt(2)
    grid: dict[tuple[int, int], Pt] = {}

    def gpos(p: Pt) -> tuple[int, int]:
        return (int((p[0] - minx) / cell), int((p[1] - miny) / cell))

    def fits(p: Pt) -> bool:
        gx, gy = gpos(p)
        for dx in range(-2, 3):
            for dy in range(-2, 3):
                q = grid.get((gx + dx, gy + dy))
                if q is not None and math.hypot(p[0] - q[0], p[1] - q[1]) < radius:
                    return False
        return True

    first = _rand_in_poly(poly, rng)
    if first is None:
        return []
    samples = [first]
    active = [first]
    grid[gpos(first)] = first

    while active:
        i = int(rng.integers(len(active)))
        center = active[i]
        placed = False
        for _ in range(k):
            ang = float(rng.uniform(0, 2 * math.pi))
            r = float(rng.uniform(radius, 2 * radius))
            p = (center[0] + r * math.cos(ang), center[1] + r * math.sin(ang))
            if not (minx <= p[0] <= maxx and miny <= p[1] <= maxy):
                continue
            if not poly.contains(Point(p)):
                continue
            if fits(p):
                samples.append(p)
                active.append(p)
                grid[gpos(p)] = p
                placed = True
                break
        if not placed:
            active.pop(i)
    return samples


def running_stitches(
    polyline: list[Pt], thread_code: str, max_len: float = MAX_STITCH_MM
) -> list[Stitch]:
    """Emit running/back stitches along a polyline, split to obey the max length."""
    out: list[Stitch] = []
    for a, b in zip(polyline, polyline[1:], strict=False):
        length = math.hypot(b[0] - a[0], b[1] - a[1])
        if length < MIN_STITCH_MM:
            continue
        n = max(1, math.ceil(length / max_len))
        for i in range(n):
            t0, t1 = i / n, (i + 1) / n
            p0 = (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0)
            p1 = (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)
            if math.hypot(p1[0] - p0[0], p1[1] - p0[1]) >= MIN_STITCH_MM:
                out.append(Stitch(kind=StitchKind.run, points=(p0, p1), thread_code=thread_code))
    return out
