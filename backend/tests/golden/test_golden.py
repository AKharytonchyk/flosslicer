"""Golden regression (Constitution Principle VII, T095).

Records blessed outputs (distinct-thread / region / stitch counts) for reference
images. A change past tolerance FAILS until deliberately re-blessed by setting
FLOSSLICER_BLESS=1 (which rewrites the golden file). First run self-blesses.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from flosslicer.image_io import load_rgb
from flosslicer.models import RunConfig, SizeMode, SizeSpec, ThreadSpec
from flosslicer.palettes.loader import load_catalog
from flosslicer.pipeline.palette import build_palette
from flosslicer.pipeline.plan import build_plan
from flosslicer.pipeline.preprocess import preprocess

GOLDEN = Path(__file__).parent / "golden.json"
REFERENCES = {
    "flower": {
        "image": "tests/fixtures/flower.png",
        "width": 120,
        "height": 120,
        "strands": 3,
        "n": 6,
    },
}


def _metrics(spec: dict) -> dict:
    cfg = RunConfig(
        size=SizeSpec(mode=SizeMode.wh, width_mm=spec["width"], height_mm=spec["height"]),
        thread=ThreadSpec(strands=spec["strands"]),
        target_colors=spec["n"],
        seed=0,
        mode="full",
    )
    rgb, _ = load_rgb(spec["image"])
    pre = preprocess(rgb, cfg)
    pal = build_palette(pre.lab, cfg, load_catalog("dmc"))
    plan = build_plan(pre, pal, cfg)
    return {
        "distinct": pal.result.distinct_count,
        "regions": len(plan.regions),
        "stitches": sum(plan.totals.values()),
    }


def test_golden_references():
    current = {name: _metrics(spec) for name, spec in REFERENCES.items()}

    if os.environ.get("FLOSSLICER_BLESS") or not GOLDEN.exists():
        GOLDEN.write_text(json.dumps(current, indent=2, sort_keys=True))
        pytest.skip("golden blessed (first run or FLOSSLICER_BLESS=1)")

    blessed = json.loads(GOLDEN.read_text())
    for name, cur in current.items():
        exp = blessed[name]
        assert cur["distinct"] == exp["distinct"], f"{name}: distinct thread count changed"
        assert abs(cur["regions"] - exp["regions"]) <= 1, f"{name}: region count moved > 1"
        assert abs(cur["stitches"] - exp["stitches"]) <= max(20, 0.05 * exp["stitches"]), (
            f"{name}: stitch count moved > 5% (re-bless with FLOSSLICER_BLESS=1 if intended)"
        )
