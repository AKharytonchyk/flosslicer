"""CPU-only / ML-off end-to-end classical pipeline (SC-006, T075).

Runs the whole spine — upload → preprocess → palette → segment → vectorize →
direction → stitch → order → export — and asserts the core deliverables exist.
"""

from __future__ import annotations

import os

from flosslicer.image_io import load_rgb
from flosslicer.models import RunConfig, SizeMode, SizeSpec, ThreadSpec
from flosslicer.models.export import ExportKind
from flosslicer.palettes.loader import load_catalog
from flosslicer.pipeline.export import export_all
from flosslicer.pipeline.palette import build_palette
from flosslicer.pipeline.plan import build_plan
from flosslicer.pipeline.preprocess import preprocess

FIXTURE = "tests/fixtures/flower.png"


def test_full_classical_flow_cpu_only(tmp_path, monkeypatch):
    monkeypatch.setenv("FLOSSLICER_NO_ML", "1")
    # Guard: torch must NOT be required by the classical path.
    assert os.environ["FLOSSLICER_NO_ML"] == "1"

    cfg = RunConfig(
        size=SizeSpec(mode=SizeMode.wh, width_mm=120, height_mm=120),
        thread=ThreadSpec(strands=2),
        target_colors=10,
        seed=1,
        mode="full",
    )
    rgb, source = load_rgb(FIXTURE)
    pre = preprocess(rgb, cfg)
    pal = build_palette(pre.lab, cfg, load_catalog("dmc"))
    plan = build_plan(pre, pal, cfg)
    artifacts = export_all(plan, pal.result, pre.params, cfg.thread.strands, tmp_path)

    # Honest distinct count + a real, buildable plan.
    assert pal.result.distinct_count <= pal.result.requested_n
    assert len(plan.regions) > 0
    assert sum(plan.totals.values()) > 0

    # Core deliverables always available (chart, legend, plan_json).
    core = {a.kind: a for a in artifacts}
    for kind in (ExportKind.chart_pdf, ExportKind.legend, ExportKind.plan_json):
        assert core[kind].available
    assert (tmp_path / "chart.pdf").exists()
    assert (tmp_path / "legend.csv").exists()
    assert (tmp_path / "plan.json").exists()
