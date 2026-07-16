"""Interactive-cost check (SC-002, T098).

The cached color hierarchy is what makes changing N feel instant: a re-cut (the
palette-down path) must be far cheaper than the initial hierarchy build.
"""

from __future__ import annotations

import time

from flosslicer.image_io import load_rgb
from flosslicer.models import RunConfig, SizeMode, SizeSpec, ThreadSpec
from flosslicer.palettes.loader import load_catalog
from flosslicer.pipeline.palette import build_hierarchy, cut_and_snap
from flosslicer.pipeline.preprocess import preprocess

CATALOG = load_catalog("dmc")


def _cfg(n: int) -> RunConfig:
    return RunConfig(
        size=SizeSpec(mode=SizeMode.wh, width_mm=150, height_mm=150),
        thread=ThreadSpec(strands=2),
        target_colors=n,
        seed=0,
    )


def test_recut_is_fast_and_far_cheaper_than_build():
    rgb, _ = load_rgb("tests/fixtures/flower.png")
    pre = preprocess(rgb, _cfg(12))

    t0 = time.perf_counter()
    hierarchy = build_hierarchy(pre.lab, _cfg(12))
    build_s = time.perf_counter() - t0

    t1 = time.perf_counter()
    cut_and_snap(hierarchy, 8, CATALOG, None, 8)
    recut_s = time.perf_counter() - t1

    # A re-cut should be well under a second (feels instant) and much cheaper than build.
    assert recut_s < 1.0
    assert recut_s < build_s
