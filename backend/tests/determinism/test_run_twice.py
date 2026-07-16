"""Determinism: the full plan is byte-identical across runs (SC-005, T081)."""

from __future__ import annotations

from flosslicer.image_io import load_rgb
from flosslicer.models import RunConfig, SizeMode, SizeSpec, ThreadSpec
from flosslicer.palettes.loader import load_catalog
from flosslicer.pipeline.palette import build_palette
from flosslicer.pipeline.plan import build_plan
from flosslicer.pipeline.preprocess import preprocess

FIXTURE = "tests/fixtures/flower.png"


def _slice(seed: int) -> str:
    cfg = RunConfig(
        size=SizeSpec(mode=SizeMode.wh, width_mm=100, height_mm=100),
        thread=ThreadSpec(strands=2),
        target_colors=8,
        seed=seed,
        mode="full",
    )
    rgb, _ = load_rgb(FIXTURE)
    pre = preprocess(rgb, cfg)
    pal = build_palette(pre.lab, cfg, load_catalog("dmc"))
    return build_plan(pre, pal, cfg).model_dump_json()


def test_run_twice_is_byte_identical():
    assert _slice(seed=42) == _slice(seed=42)


def test_different_seed_may_differ_but_stays_valid():
    # Not asserting inequality (a simple image can coincide); just that both run.
    assert _slice(seed=1)
    assert _slice(seed=2)
