"""Long-and-short fill: directional shading across broad areas.

Scan lines run ALONG the major axis; each crossing is walked and broken into stitches
with seeded staggered/jittered lengths (alternating long/short) so rows interlock.
"""

from __future__ import annotations

import math

import numpy as np
from shapely.geometry import Point as ShapelyPoint

from ...models.stitch import Stitch, StitchKind
from ..direction import Shape
from .constants import MAX_STITCH_MM, MIN_STITCH_MM
from .scan import Point, scan_segments


def _dist(a: Point, b: Point) -> float:
    return math.hypot(b[0] - a[0], b[1] - a[1])


def generate(
    poly,
    shape: Shape,
    spacing_mm: float,
    w_mm: float,
    rng: np.random.Generator,
    thread_code: str,
) -> list[Stitch]:
    along = shape.angle_deg
    base = min(MAX_STITCH_MM, max(2.0, 4.0 * w_mm))  # target long-stitch length
    short = 0.6 * base
    stitches: list[Stitch] = []

    for row, p0, p1 in scan_segments(poly, along, spacing_mm):
        length = _dist(p0, p1)
        if length < MIN_STITCH_MM:
            continue
        ux = (p1[0] - p0[0]) / length
        uy = (p1[1] - p0[1]) / length
        # Stagger: alternate rows start on the "short" phase so seams interlock.
        pos = 0.0
        k = 0 if row % 2 == 0 else 1
        while pos < length - 1e-9:
            target = base if k % 2 == 0 else short
            jitter = float(rng.uniform(-0.15, 0.15)) * base
            ln = max(MIN_STITCH_MM, min(MAX_STITCH_MM, target + jitter))
            ln = min(ln, length - pos)
            if ln < MIN_STITCH_MM:
                break
            a = (p0[0] + ux * pos, p0[1] + uy * pos)
            b = (p0[0] + ux * (pos + ln), p0[1] + uy * (pos + ln))
            stitches.append(Stitch(kind=StitchKind.satin, points=(a, b), thread_code=thread_code))
            pos += ln
            k += 1
    return stitches


def generate_flow(
    poly,
    field: np.ndarray,
    spacing_mm: float,
    w_mm: float,
    px_per_mm: float,
    rng: np.random.Generator,
    thread_code: str,
) -> list[Stitch]:
    """Long-and-short shading that FOLLOWS a per-pixel orientation field (flow mode).

    Stitches are centered on a staggered grid over the region and oriented by the
    local field angle, so they curve with the subject (petals radiate, fur grains).
    """
    base = min(MAX_STITCH_MM, max(2.0, 4.0 * w_mm))
    fh, fw = field.shape
    minx, miny, maxx, maxy = poly.bounds
    stitches: list[Stitch] = []

    y = miny
    row = 0
    while y <= maxy:
        x = minx + (base / 2 if row % 2 else 0.0)
        while x <= maxx:
            if poly.contains(ShapelyPoint(x, y)):
                fx, fy = int(round(x * px_per_mm)), int(round(y * px_per_mm))
                ang = float(field[fy, fx]) if 0 <= fy < fh and 0 <= fx < fw else 0.0
                target = base if row % 2 == 0 else 0.6 * base
                ln = target + float(rng.uniform(-0.15, 0.15)) * base
                ln = max(MIN_STITCH_MM, min(MAX_STITCH_MM, ln))
                half = ln / 2
                a = (x - half * math.cos(ang), y - half * math.sin(ang))
                b = (x + half * math.cos(ang), y + half * math.sin(ang))
                stitches.append(
                    Stitch(kind=StitchKind.satin, points=(a, b), thread_code=thread_code)
                )
            x += base
        y += spacing_mm
        row += 1
    return stitches
