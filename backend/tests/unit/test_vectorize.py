"""Vectorize stage: mm rings from region masks (T048)."""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon

from flosslicer.models import DerivedParams
from flosslicer.pipeline.segment import segment
from flosslicer.pipeline.vectorize import vectorize


def _params() -> DerivedParams:
    return DerivedParams(
        w_mm=0.5,
        px_per_mm=4.0,
        grid_w=40,
        grid_h=40,
        density_per_mm=2.0,
        min_region_area_mm2=0.5,
        blur_scale_mm=0.5,
    )


def test_rings_are_in_mm_with_expected_area():
    params = _params()
    indexed = np.zeros((40, 40), dtype=np.int64)
    indexed[:, 20:] = 1  # right half is cluster 1: 20px * 40px = 800px
    seg = segment(indexed, params)
    regions = vectorize(seg, params)
    assert len(regions) == 2

    r1 = next(r for r in regions if r.cluster_id == 1)
    poly = Polygon(r1.outer)
    # 20px wide × 40px tall at 4 px/mm = 5mm × 10mm = 50 mm² (± simplification/contour).
    assert 40.0 < poly.area < 60.0
    xs = [p[0] for p in r1.outer]
    assert max(xs) <= 40 / 4.0 + 0.5  # within the 10mm working width


def test_regions_have_positive_area_and_valid_polygons():
    params = _params()
    indexed = np.zeros((40, 40), dtype=np.int64)
    indexed[10:30, 10:30] = 1
    seg = segment(indexed, params)
    for r in vectorize(seg, params):
        assert r.area_mm2 > 0
        assert Polygon(r.outer).is_valid
