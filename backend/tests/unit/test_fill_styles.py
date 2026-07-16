"""Each fill style produces limit-obeying, deterministic stitches (T055–T058)."""

from __future__ import annotations

import math

import numpy as np
import pytest

from flosslicer.models import DerivedParams, FillStyle, FillStyleKind, Region
from flosslicer.pipeline.direction import pca_shape
from flosslicer.pipeline.stitch import MAX_STITCH_MM, MIN_STITCH_MM, stitch_region

ALL_KINDS = list(FillStyleKind)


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


def _square_region(side: float = 20.0) -> tuple[Region, np.ndarray]:
    ring = ((0.0, 0.0), (side, 0.0), (side, side), (0.0, side))
    region = Region(id=0, cluster_id=0, outer=ring, area_mm2=side * side)
    mask = np.ones((int(side * 3), int(side * 3)), dtype=bool)
    return region, mask


@pytest.mark.parametrize("kind", ALL_KINDS)
def test_style_stitches_obey_limits(kind: FillStyleKind):
    params = _params()
    region, mask = _square_region()
    region = region.model_copy(update={"fill_style": FillStyle(kind=kind)})
    shape = pca_shape(mask)
    stitches = stitch_region(region, shape, params, np.random.default_rng(0), "310")
    for s in stitches:
        for a, b in zip(s.points, s.points[1:], strict=False):
            length = math.hypot(b[0] - a[0], b[1] - a[1])
            assert MIN_STITCH_MM - 1e-6 <= length <= MAX_STITCH_MM + 1e-6


@pytest.mark.parametrize("kind", ALL_KINDS)
def test_style_is_deterministic(kind: FillStyleKind):
    params = _params()
    region, mask = _square_region()
    region = region.model_copy(update={"fill_style": FillStyle(kind=kind)})
    shape = pca_shape(mask)
    a = stitch_region(region, shape, params, np.random.default_rng(3), "310")
    b = stitch_region(region, shape, params, np.random.default_rng(3), "310")
    assert [s.model_dump() for s in a] == [s.model_dump() for s in b]


@pytest.mark.parametrize(
    "kind",
    [FillStyleKind.satin, FillStyleKind.long_and_short, FillStyleKind.seed_scatter,
     FillStyleKind.french_knots, FillStyleKind.open_mesh, FillStyleKind.stroke_only],
)
def test_style_produces_some_stitches(kind: FillStyleKind):
    params = _params()
    region, mask = _square_region(24.0)
    region = region.model_copy(update={"fill_style": FillStyle(kind=kind)})
    shape = pca_shape(mask)
    stitches = stitch_region(region, shape, params, np.random.default_rng(0), "310")
    assert len(stitches) > 0
