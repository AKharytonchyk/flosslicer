"""Export stage: chart PDF, legend, plan JSON, machine file (T074)."""

from __future__ import annotations

from flosslicer.image_io import load_rgb
from flosslicer.models import RunConfig, SizeMode, SizeSpec, ThreadSpec
from flosslicer.models.export import ExportKind
from flosslicer.palettes.loader import load_catalog
from flosslicer.pipeline.export import (
    chart_pdf,
    export_all,
    legend_csv,
    machine_file,
    shopping_list,
)
from flosslicer.pipeline.palette import build_palette
from flosslicer.pipeline.plan import build_plan
from flosslicer.pipeline.preprocess import preprocess

FIXTURE = "tests/fixtures/flower.png"


def _plan_and_palette():
    cfg = RunConfig(
        size=SizeSpec(mode=SizeMode.wh, width_mm=90, height_mm=90),
        thread=ThreadSpec(strands=3),
        target_colors=6,
        seed=0,
        mode="full",
    )
    rgb, _ = load_rgb(FIXTURE)
    pre = preprocess(rgb, cfg)
    pal = build_palette(pre.lab, cfg, load_catalog("dmc"))
    return build_plan(pre, pal, cfg), pal, pre


def test_shopping_list_matches_palette_and_labels_estimates():
    plan, pal, _ = _plan_and_palette()
    items = shopping_list(plan, pal.result, strands=3)
    assert len(items) > 0
    codes = {i.thread.code for i in items}
    distinct = {c.effective_thread.code for c in pal.result.clusters if c.effective_thread}
    assert codes == distinct  # legend matches the palette's threads
    assert all(i.is_estimate for i in items)
    assert all(0 <= i.coverage <= 1 for i in items)


def test_chart_and_legend_and_plan_written(tmp_path):
    plan, pal, _ = _plan_and_palette()
    items = shopping_list(plan, pal.result, 3)
    chart = chart_pdf(plan, items, tmp_path / "chart.pdf")
    legend = legend_csv(items, tmp_path / "legend.csv")
    assert chart.kind is ExportKind.chart_pdf and chart.available
    assert (tmp_path / "chart.pdf").read_bytes()[:4] == b"%PDF"
    assert legend.available
    assert "code" in (tmp_path / "legend.csv").read_text().splitlines()[0]


def test_machine_file_reports_availability(tmp_path):
    plan, _, _ = _plan_and_palette()
    art = machine_file(plan, tmp_path / "pattern.pes", "pes")
    # pyembroidery is a base dep, so this should be produced (not fatal either way).
    assert art.kind is ExportKind.machine_pes
    if art.available:
        assert (tmp_path / "pattern.pes").exists()
    else:
        assert art.reason  # non-fatal, reason given


def test_export_all_bundle(tmp_path):
    plan, pal, pre = _plan_and_palette()
    arts = export_all(plan, pal.result, pre.params, 3, tmp_path)
    kinds = {a.kind for a in arts}
    assert {ExportKind.chart_pdf, ExportKind.legend, ExportKind.plan_json} <= kinds
