"""Flow-mode direction field: smoothness + wrap safety (T051)."""

from __future__ import annotations

import math

import numpy as np

from flosslicer.image_io import load_rgb
from flosslicer.models import RunConfig, SizeMode, SizeSpec, ThreadSpec
from flosslicer.palettes.loader import load_catalog
from flosslicer.pipeline.direction import direction_flow, flow_field, pca_shape
from flosslicer.pipeline.palette import build_palette
from flosslicer.pipeline.plan import build_plan
from flosslicer.pipeline.preprocess import preprocess
from flosslicer.pipeline.stitch import MAX_STITCH_MM, MIN_STITCH_MM


def test_flow_field_shape_and_range():
    mask = np.zeros((40, 40), dtype=bool)
    mask[8:32, 8:32] = True
    f = flow_field(mask)
    assert f.shape == (40, 40)
    # Angles are finite and within a rotation of [-pi, pi].
    assert np.all(np.isfinite(f))
    assert f[mask].min() >= -2 * math.pi and f[mask].max() <= 2 * math.pi


def test_flow_field_is_smooth_interior():
    # Neighboring interior orientations should differ little (harmonic => smooth).
    mask = np.zeros((50, 50), dtype=bool)
    mask[5:45, 5:45] = True
    f = flow_field(mask)
    c, s = np.cos(2 * f), np.sin(2 * f)
    # double-angle gradient magnitude stays small in the interior
    gy, gx = np.gradient(c)
    gy2, gx2 = np.gradient(s)
    interior = np.zeros_like(mask)
    interior[10:40, 10:40] = True
    grad = np.sqrt(gx[interior] ** 2 + gy[interior] ** 2 + gx2[interior] ** 2 + gy2[interior] ** 2)
    assert float(grad.mean()) < 0.25


def test_direction_flow_returns_field_and_angle():
    mask = np.zeros((30, 30), dtype=bool)
    mask[5:25, 10:20] = True
    shape = pca_shape(mask)
    d, field = direction_flow(mask, shape)
    assert d.mode.value == "flow"
    assert field.shape == mask.shape


def test_flow_plan_obeys_limits():
    cfg = RunConfig(
        size=SizeSpec(mode=SizeMode.wh, width_mm=90, height_mm=90),
        thread=ThreadSpec(strands=3),
        target_colors=6,
        seed=0,
        mode="full",
        direction_mode="flow",
    )
    rgb, _ = load_rgb("tests/fixtures/flower.png")
    pre = preprocess(rgb, cfg)
    pal = build_palette(pre.lab, cfg, load_catalog("dmc"))
    plan = build_plan(pre, pal, cfg)
    assert len(plan.stitches) > 0
    for s in plan.stitches:
        for a, b in zip(s.points, s.points[1:], strict=False):
            length = math.hypot(b[0] - a[0], b[1] - a[1])
            assert MIN_STITCH_MM - 1e-6 <= length <= MAX_STITCH_MM + 1e-6
