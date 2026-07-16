"""Stage 6 — stitch: the fill-style library orchestrator.

Selects a generator per region (auto or overridden), produces stitches, and clamps
every stitch to the physical length limits (physical realizability, Principle VI).
"""

from __future__ import annotations

import math

import numpy as np
from shapely.geometry import Polygon

from ...models.config import DerivedParams
from ...models.geometry import Region
from ...models.stitch import FillStyle, FillStyleKind, RenderMode, Stitch
from ..direction import Shape
from . import french_knots, long_and_short, open_mesh, satin, seed_scatter, stroke
from .constants import MAX_STITCH_MM, MIN_STITCH_MM
from .registry import choose_style
from .sampling import running_stitches

__all__ = ["choose_style", "stitch_region", "polygon_of", "MAX_STITCH_MM", "MIN_STITCH_MM"]


def polygon_of(region: Region) -> Polygon:
    poly = Polygon(region.outer, holes=[list(h) for h in region.holes])
    if not poly.is_valid:
        poly = poly.buffer(0)
    return poly


def _within_limits(s: Stitch) -> bool:
    pts = s.points
    for a, b in zip(pts, pts[1:], strict=False):
        length = math.hypot(b[0] - a[0], b[1] - a[1])
        if length < MIN_STITCH_MM - 1e-9 or length > MAX_STITCH_MM + 1e-9:
            return False
    return True


def stitch_region(
    region: Region,
    shape: Shape,
    params: DerivedParams,
    rng: np.random.Generator,
    thread_code: str,
    style: FillStyle | None = None,
    flow_field: np.ndarray | None = None,
) -> list[Stitch]:
    style = style or region.fill_style or choose_style(shape, params, region.semantic_label)
    poly = polygon_of(region)
    if poly.is_empty or poly.area <= 0:
        return []
    spacing = 1.0 / params.density_per_mm
    kind = style.kind

    if kind is FillStyleKind.stroke_only:
        fill: list[Stitch] = []
    elif kind is FillStyleKind.long_and_short:
        if flow_field is not None:
            fill = long_and_short.generate_flow(
                poly, flow_field, spacing, params.w_mm, params.px_per_mm, rng, thread_code
            )
        else:
            fill = long_and_short.generate(poly, shape, spacing, params.w_mm, rng, thread_code)
    elif kind is FillStyleKind.open_mesh:
        fill = open_mesh.generate(poly, params.w_mm, rng, thread_code)
    elif kind is FillStyleKind.seed_scatter:
        fill = seed_scatter.generate(poly, params.w_mm, rng, thread_code)
    elif kind is FillStyleKind.french_knots:
        fill = french_knots.generate(poly, params.w_mm, rng, thread_code)
    else:  # satin
        fill = satin.generate(poly, shape, spacing, thread_code)

    stitches: list[Stitch] = []
    # render_mode: stroke or both add the contour outline; open_mesh/stroke_only are
    # inherently stroked, so don't double-stroke them.
    wants_outline = region.render_mode in (RenderMode.stroke, RenderMode.fill_and_stroke)
    if kind is FillStyleKind.stroke_only:
        stitches.extend(stroke.generate(region, poly, thread_code))
    else:
        if region.render_mode is not RenderMode.stroke:
            stitches.extend(fill)
        if wants_outline and kind is not FillStyleKind.open_mesh:
            stitches.extend(running_stitches(list(poly.exterior.coords), thread_code))

    return [s for s in stitches if _within_limits(s)]
