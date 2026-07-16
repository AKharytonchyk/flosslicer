"""Estimate-labeling audit (Constitution Principle VII, SC-010, T097).

Numbers derived from estimates (thread width, match quality, buy amount, ML output)
must be labeled as estimates end to end.
"""

from __future__ import annotations

from flosslicer.calibration import derive
from flosslicer.image_io import load_rgb
from flosslicer.models import RunConfig, SizeMode, SizeSpec, ThreadSpec
from flosslicer.models.enrich import EnrichArtifacts
from flosslicer.palettes.loader import load_catalog
from flosslicer.pipeline.export import shopping_list
from flosslicer.pipeline.palette import build_palette
from flosslicer.pipeline.plan import build_plan
from flosslicer.pipeline.preprocess import preprocess


def test_derived_params_are_flagged_estimate():
    dp = derive(SizeSpec(mode=SizeMode.wh, width_mm=100, height_mm=100), ThreadSpec(strands=2), 2.5)
    assert dp.is_estimate is True


def test_enrich_artifacts_flagged_estimate():
    assert EnrichArtifacts().is_estimate is True


def test_palette_match_and_shopping_amounts_are_estimates():
    cfg = RunConfig(
        size=SizeSpec(mode=SizeMode.wh, width_mm=90, height_mm=90),
        thread=ThreadSpec(strands=3),
        target_colors=6,
        seed=0,
        mode="full",
    )
    rgb, _ = load_rgb("tests/fixtures/flower.png")
    pre = preprocess(rgb, cfg)
    pal = build_palette(pre.lab, cfg, load_catalog("dmc"))
    # match quality is derived from a ΔE estimate
    assert any(c.match_delta_e is not None for c in pal.result.clusters)
    plan = build_plan(pre, pal, cfg)
    for item in shopping_list(plan, pal.result, 3):
        assert item.is_estimate is True
        assert item.amount_unit  # a unit is stated for the estimate
