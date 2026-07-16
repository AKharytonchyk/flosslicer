"""Segment stage: components, min-area merge, fabric exclusion (T046)."""

from __future__ import annotations

import numpy as np

from flosslicer.models import DerivedParams
from flosslicer.pipeline.segment import segment


def _params(min_area: float) -> DerivedParams:
    return DerivedParams(
        w_mm=0.7,
        px_per_mm=4.0,
        grid_w=40,
        grid_h=40,
        density_per_mm=1.5,
        min_region_area_mm2=min_area,
        blur_scale_mm=0.7,
    )


def test_two_blocks_become_two_regions():
    indexed = np.zeros((40, 40), dtype=np.int64)
    indexed[:, 20:] = 1
    out = segment(indexed, _params(0.5))
    assert len(out.regions) == 2
    assert {r["cluster_id"] for r in out.regions} == {0, 1}


def test_sub_min_speck_is_merged_away():
    indexed = np.zeros((40, 40), dtype=np.int64)
    indexed[0:2, 0:2] = 1  # a 2x2 speck of cluster 1 in a sea of cluster 0
    # At px_per_mm=4, one pixel = 1/16 mm²; a 2x2 speck = 0.25 mm². min_area=1.0 drops it.
    out = segment(indexed, _params(1.0))
    assert len(out.regions) == 1
    assert out.regions[0]["cluster_id"] == 0


def test_fabric_cluster_is_excluded():
    indexed = np.zeros((40, 40), dtype=np.int64)
    indexed[:, 20:] = 1
    out = segment(indexed, _params(0.5), fabric_ids=frozenset({0}))
    assert len(out.regions) == 1
    assert out.regions[0]["cluster_id"] == 1
    # Fabric pixels are marked -1.
    assert (out.labels_img[:, :20] == -1).all()
