"""Physical realizability: every stitch obeys the length limits (T060, SC-007).

Uses hypothesis to vary rectangle size/orientation and both fill styles.
"""

from __future__ import annotations

import math

import numpy as np
from hypothesis import given, settings
from hypothesis import strategies as st
from shapely.geometry import Point, Polygon

from flosslicer.models import DerivedParams, FillStyle, FillStyleKind, Region
from flosslicer.pipeline.direction import pca_shape
from flosslicer.pipeline.stitch import MAX_STITCH_MM, MIN_STITCH_MM, stitch_region


def _params() -> DerivedParams:
    return DerivedParams(
        w_mm=0.7,
        px_per_mm=3.0,
        grid_w=100,
        grid_h=100,
        density_per_mm=1.0 / (0.85 * 0.7),
        min_region_area_mm2=(2 * 0.7) ** 2,
        blur_scale_mm=0.7,
    )


def _rect_region(w_mm: float, h_mm: float) -> tuple[Region, object]:
    ring = ((0.0, 0.0), (w_mm, 0.0), (w_mm, h_mm), (0.0, h_mm))
    region = Region(id=0, cluster_id=0, outer=ring, area_mm2=w_mm * h_mm)
    # A pixel mask for PCA (3 px/mm).
    mask = np.zeros((int(h_mm * 3) + 2, int(w_mm * 3) + 2), dtype=bool)
    mask[1:-1, 1:-1] = True
    return region, mask


@settings(max_examples=40, deadline=None)
@given(
    w_mm=st.floats(3.0, 40.0),
    h_mm=st.floats(3.0, 40.0),
    kind=st.sampled_from([FillStyleKind.satin, FillStyleKind.long_and_short]),
)
def test_every_stitch_within_length_limits(w_mm: float, h_mm: float, kind: FillStyleKind):
    params = _params()
    region, mask = _rect_region(w_mm, h_mm)
    region = region.model_copy(update={"fill_style": FillStyle(kind=kind)})
    shape = pca_shape(mask)
    rng = np.random.default_rng(0)
    stitches = stitch_region(region, shape, params, rng, "310")
    for s in stitches:
        for a, b in zip(s.points, s.points[1:], strict=False):
            length = math.hypot(b[0] - a[0], b[1] - a[1])
            assert MIN_STITCH_MM - 1e-6 <= length <= MAX_STITCH_MM + 1e-6


def test_broad_region_produces_stitches_inside_the_shape():
    params = _params()
    region, mask = _rect_region(20.0, 20.0)
    shape = pca_shape(mask)
    stitches = stitch_region(region, shape, params, np.random.default_rng(0), "310")
    assert len(stitches) > 0
    poly = Polygon(region.outer).buffer(0.6)
    for s in stitches:
        for pt in s.points:
            assert poly.covers(Point(pt))
