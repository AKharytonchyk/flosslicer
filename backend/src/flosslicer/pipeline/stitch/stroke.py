"""Stroke-only fill: the contour (and any vein polylines) as running/back stitches,
with no area fill.
"""

from __future__ import annotations

from shapely.geometry import Polygon

from ...models.geometry import Region
from ...models.stitch import Stitch
from .sampling import running_stitches


def generate(region: Region, poly: Polygon, thread_code: str) -> list[Stitch]:
    stitches: list[Stitch] = list(running_stitches(list(poly.exterior.coords), thread_code))
    for hole in poly.interiors:
        stitches.extend(running_stitches(list(hole.coords), thread_code))
    for vein in region.veins:
        stitches.extend(running_stitches(list(vein), thread_code))
    return stitches
