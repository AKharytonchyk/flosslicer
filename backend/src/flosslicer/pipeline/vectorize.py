"""Stage 4 — vectorize.

Marching-squares contours per region → Shapely polygons → Douglas-Peucker simplify
(tolerance ∝ thread width) → rings in mm. Holes are kept; interior vein polylines are
added with the stroke/open-mesh styles in a later pass.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon
from skimage.measure import find_contours

from ..models.config import DerivedParams
from ..models.geometry import Region
from ..runner import register_stage
from .segment import SegmentOutput


def _ring_mm(contour: np.ndarray, px_per_mm: float) -> list[tuple[float, float]]:
    # contour rows are (row=y, col=x) in pixels → (x_mm, y_mm)
    return [(float(c) / px_per_mm, float(r) / px_per_mm) for r, c in contour]


@register_stage("vectorize")
def vectorize(seg: SegmentOutput, params: DerivedParams) -> list[Region]:
    px = params.px_per_mm
    tol_mm = max(0.4 * params.w_mm, 0.5 / px)
    regions: list[Region] = []

    for meta in seg.regions:
        rid = meta["id"]
        mask = seg.labels_img == rid
        # Pad so contours of edge-touching regions close properly.
        padded = np.pad(mask.astype(float), 1)
        contours = find_contours(padded, 0.5)
        rings = []
        for c in contours:
            c = c - 1  # undo pad
            if len(c) >= 4:
                rings.append(_ring_mm(c, px))
        if not rings:
            continue

        polys = []
        for ring in rings:
            p = Polygon(ring)
            if not p.is_valid:
                p = p.buffer(0)
            if p.area > 0:
                polys.append((p, ring))
        if not polys:
            continue

        outer_poly, _ = max(polys, key=lambda pr: pr[0].area)
        holes = [ring for p, ring in polys if p is not outer_poly and outer_poly.contains(p)]

        simplified = outer_poly.simplify(tol_mm, preserve_topology=True)
        if simplified.geom_type == "MultiPolygon":
            simplified = max(simplified.geoms, key=lambda g: g.area)
        if simplified.is_empty or simplified.area <= 0:
            continue

        outer_coords = tuple((float(x), float(y)) for x, y in simplified.exterior.coords)
        hole_rings = tuple(
            tuple((float(x), float(y)) for x, y in Polygon(h).simplify(tol_mm).exterior.coords)
            for h in holes
        )
        regions.append(
            Region(
                id=rid,
                cluster_id=meta["cluster_id"],
                outer=outer_coords,
                holes=hole_rings,
                area_mm2=meta["area_mm2"],
            )
        )
    return regions
