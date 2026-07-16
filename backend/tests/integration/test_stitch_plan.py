"""End-to-end classical stitch plan (segment→order) on a reference image.

CPU-only / ML-off; also a determinism check on the whole plan (SC-005/SC-007).
"""

from __future__ import annotations

import math

from flosslicer.image_io import load_rgb
from flosslicer.models import RunConfig, SizeMode, SizeSpec, ThreadSpec
from flosslicer.palettes.loader import load_catalog
from flosslicer.pipeline.palette import build_palette
from flosslicer.pipeline.plan import build_plan
from flosslicer.pipeline.preprocess import preprocess
from flosslicer.pipeline.stitch import MAX_STITCH_MM, MIN_STITCH_MM

FIXTURE = "tests/fixtures/flower.png"


def _cfg(seed: int = 0) -> RunConfig:
    return RunConfig(
        size=SizeSpec(mode=SizeMode.wh, width_mm=90, height_mm=90),
        thread=ThreadSpec(strands=3),
        target_colors=6,
        seed=seed,
        mode="full",
    )


def _plan(cfg: RunConfig):
    rgb, _ = load_rgb(FIXTURE)
    pre = preprocess(rgb, cfg)
    palette_out = build_palette(pre.lab, cfg, load_catalog("dmc"))
    return build_plan(pre, palette_out, cfg)


def test_plan_has_regions_and_stitches():
    plan = _plan(_cfg())
    assert len(plan.regions) > 0
    assert len(plan.stitches) > 0
    # Every region records a style, a direction, and a stitch count.
    for r in plan.regions:
        assert r.fill_style is not None
        assert r.direction is not None
        assert r.stitch_count >= 0
    # order covers every region exactly once.
    assert sorted(plan.order) == sorted(r.id for r in plan.regions)


def test_plan_stitches_obey_limits():
    plan = _plan(_cfg())
    for s in plan.stitches:
        for a, b in zip(s.points, s.points[1:], strict=False):
            length = math.hypot(b[0] - a[0], b[1] - a[1])
            assert MIN_STITCH_MM - 1e-6 <= length <= MAX_STITCH_MM + 1e-6


def test_plan_is_deterministic():
    a = _plan(_cfg(seed=7))
    b = _plan(_cfg(seed=7))
    assert a.model_dump_json() == b.model_dump_json()
