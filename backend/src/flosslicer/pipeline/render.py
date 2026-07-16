"""Preview rendering helpers derived from a PaletteOutput.

The flat quantized image (the photo repainted in the chosen threads) is the cheap,
live-drag preview layer. The full-quality thread simulation is added in US3.
"""

from __future__ import annotations

import numpy as np

from ..models.config import DerivedParams
from ..models.geometry import StitchPlan
from .palette import PaletteOutput

_FABRIC_RGB = (232, 228, 216)  # unstitched background stand-in


def quantized_rgb(
    output: PaletteOutput, fabric_rgb: tuple[int, int, int] = _FABRIC_RGB
) -> np.ndarray:
    """Map each pixel's cut cluster to its effective thread sRGB (flat preview)."""
    ncl = len(output.result.clusters)
    lut = np.zeros((ncl, 3), dtype=np.uint8)
    for c in output.result.clusters:
        thread = c.effective_thread
        lut[c.id] = thread.srgb if thread is not None else fabric_rgb
    rgb = lut[output.indexed]
    if output.background_mask is not None:  # the spatial surround shows as fabric
        rgb = rgb.copy()
        rgb[output.background_mask] = fabric_rgb
    return rgb


def simulate(
    plan: StitchPlan,
    params: DerivedParams,
    code_to_rgb: dict[str, tuple[int, int, int]],
    fabric_rgb: tuple[int, int, int] = _FABRIC_RGB,
) -> np.ndarray:
    """Directional textured render: draw each stitch as a colored line (full-quality)."""
    from PIL import Image, ImageDraw

    img = Image.new("RGB", (params.grid_w, params.grid_h), fabric_rgb)
    draw = ImageDraw.Draw(img)
    lw = max(1, round(params.px_per_mm * params.w_mm * 0.9))
    dot = max(1.0, params.px_per_mm * params.w_mm * 0.8)
    px = params.px_per_mm
    for s in plan.stitches:
        rgb = code_to_rgb.get(s.thread_code, (80, 80, 80))
        pts = [(x * px, y * px) for x, y in s.points]
        if len(pts) >= 2:
            draw.line(pts, fill=rgb, width=lw)
        elif len(pts) == 1:  # French knot
            x, y = pts[0]
            draw.ellipse([x - dot, y - dot, x + dot, y + dot], fill=rgb)
    return np.asarray(img)
