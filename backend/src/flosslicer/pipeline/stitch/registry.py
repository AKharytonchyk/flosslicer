"""Stage 6 — fill-style selection.

Auto-pick a sensible default fill style from a region's shape/size (thin → satin,
broad → long-and-short). The maker can override per region. Other styles
(open-mesh, seed/scatter, French knots, stroke) are added in a later pass.
"""

from __future__ import annotations

from ...models.config import DerivedParams
from ...models.stitch import FillStyle, FillStyleKind
from ..direction import Shape
from .constants import ELONGATION_RATIO, SATIN_MAX_WIDTH_FACTOR


def choose_style(shape: Shape, params: DerivedParams, label: str | None = None) -> FillStyle:
    """Thin shapes → satin column; broad shapes → long-and-short.

    Satin is chosen only when the shape is genuinely NARROW (its short-axis extent
    fits a satin span). Elongation alone must not force satin onto a wide band — a
    25 mm-wide strip is long-and-short shading, not a satin column.
    """
    # Approximate short-axis extent (±2σ) in mm.
    minor_mm = 4.0 * shape.minor_std / params.px_per_mm
    ratio = shape.major_std / max(shape.minor_std, 1e-6)
    narrow = minor_mm <= SATIN_MAX_WIDTH_FACTOR * params.w_mm
    if narrow and ratio >= ELONGATION_RATIO:
        return FillStyle(kind=FillStyleKind.satin)
    return FillStyle(kind=FillStyleKind.long_and_short)
