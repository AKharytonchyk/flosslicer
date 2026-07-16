"""Stage 8 — export.

Deliverables from a finished StitchPlan:
  - a printable chart PDF (numbered regions + direction arrows), ReportLab;
  - a thread legend / shopping list with coverage, match quality, and estimated
    amounts (all estimates labeled);
  - the StitchPlan as JSON for the preview;
  - optionally a PES/DST machine file via pyembroidery.
"""

from __future__ import annotations

import math
from collections import defaultdict
from pathlib import Path

from ..models.color import PaletteResult
from ..models.config import DerivedParams
from ..models.export import ExportArtifact, ExportKind, ShoppingListItem
from ..models.geometry import StitchPlan
from ..runner import register_stage
from .palette import match_quality

# One DMC skein ≈ 8 m of the full 6-strand bundle → 48 m of single-strand equivalent.
_SKEIN_SINGLE_STRAND_M = 48.0
_KNOT_CONSUME_MM = 5.0


def _stitch_length_mm(points: tuple[tuple[float, float], ...]) -> float:
    if len(points) < 2:
        return _KNOT_CONSUME_MM
    return sum(
        math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(points, points[1:], strict=False)
    )


def shopping_list(plan: StitchPlan, palette: PaletteResult, strands: int) -> list[ShoppingListItem]:
    """Aggregate per-thread coverage + estimated skeins (all values are estimates)."""
    length_mm: dict[str, float] = defaultdict(float)
    for s in plan.stitches:
        length_mm[s.thread_code] += _stitch_length_mm(s.points)

    coverage: dict[str, float] = defaultdict(float)
    delta_e: dict[str, float | None] = {}
    thread_of = {}
    for c in palette.clusters:
        t = c.effective_thread
        if t is None:
            continue
        coverage[t.code] += c.coverage
        delta_e.setdefault(t.code, c.match_delta_e)
        thread_of[t.code] = t

    items: list[ShoppingListItem] = []
    for code, thread in thread_of.items():
        consumed_m = strands * length_mm.get(code, 0.0) / 1000.0
        skeins = math.ceil(consumed_m / _SKEIN_SINGLE_STRAND_M) if consumed_m > 0 else 0
        items.append(
            ShoppingListItem(
                thread=thread,
                coverage=min(1.0, coverage.get(code, 0.0)),
                match_quality=match_quality(delta_e.get(code)),
                estimated_amount=float(max(skeins, 1 if consumed_m > 0 else 0)),
                amount_unit="skeins",
                is_estimate=True,
            )
        )
    return sorted(items, key=lambda i: -i.coverage)


def legend_csv(items: list[ShoppingListItem], path: str | Path) -> ExportArtifact:
    import csv

    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(
            ["number", "code", "name", "coverage_pct", "match_quality", "est_skeins_estimate"]
        )
        for i, item in enumerate(items, start=1):
            w.writerow([
                i,
                item.thread.code,
                item.thread.name,
                round(item.coverage * 100, 1),
                item.match_quality,
                int(item.estimated_amount),
            ])
    return ExportArtifact(kind=ExportKind.legend, ref=str(p))


def plan_json(plan: StitchPlan, path: str | Path) -> ExportArtifact:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(plan.model_dump_json())
    return ExportArtifact(kind=ExportKind.plan_json, ref=str(p))


def _draw_legend(c, items, number_of, rgb_of, x: float, top: float, title: str) -> None:
    c.setFillColorRGB(0, 0, 0)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(x, top, title)
    c.setFont("Helvetica", 8)
    y = top - 13
    for item in items:
        r, g, b = (v / 255 for v in rgb_of[item.thread.code])
        c.setFillColorRGB(r, g, b)
        c.rect(x, y - 2, 9, 9, fill=1, stroke=1)
        c.setFillColorRGB(0, 0, 0)
        c.drawString(
            x + 15,
            y,
            f"{number_of[item.thread.code]}. {item.thread.code} {item.thread.name} "
            f"— {item.coverage * 100:.1f}% · ~{int(item.estimated_amount)} skein(s) [est]",
        )
        y -= 12


def chart_pdf(
    plan: StitchPlan,
    items: list[ShoppingListItem],
    path: str | Path,
    palette: PaletteResult | None = None,
    params: DerivedParams | None = None,
) -> ExportArtifact:
    """A maker's chart: page 1 the rendered thread preview, page 2 a color-filled
    numbered chart (numbers only on regions big enough to read, subtle direction
    ticks), plus the thread legend on both.
    """
    from PIL import Image
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm as MM
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen import canvas

    from .render import simulate

    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)

    number_of = {item.thread.code: i for i, item in enumerate(items, start=1)}
    rgb_of = {item.thread.code: item.thread.srgb for item in items}
    code_of_cluster: dict[int, str] = {}
    if palette is not None:
        for cl in palette.clusters:
            if cl.effective_thread is not None:
                code_of_cluster[cl.id] = cl.effective_thread.code

    xs = [x for r in plan.regions for x, _ in r.outer]
    ys = [y for r in plan.regions for _, y in r.outer]
    if not xs:
        p.write_bytes(b"%PDF-1.4\n%%EOF\n")
        return ExportArtifact(kind=ExportKind.chart_pdf, ref=str(p))
    minx, maxx, miny, maxy = min(xs), max(xs), min(ys), max(ys)
    pw_mm, ph_mm = max(maxx - minx, 1e-6), max(maxy - miny, 1e-6)

    page_w, page_h = A4
    margin = 18 * MM
    legend_h = 14 * MM + 12 * len(items)  # title + one row per thread
    c = canvas.Canvas(str(p), pagesize=A4)

    # ---- Page 1: rendered thread preview ("what it will look like") ----
    if params is not None and palette is not None:
        code_to_rgb = {
            cl.effective_thread.code: cl.effective_thread.srgb
            for cl in palette.clusters
            if cl.effective_thread is not None
        }
        sim = simulate(plan, params, code_to_rgb)
        c.setFillColorRGB(0, 0, 0)
        c.setFont("Helvetica-Bold", 14)
        c.drawString(margin, page_h - margin, "Thread preview")
        img_top = page_h - margin - 20
        img_h = img_top - (margin + legend_h + 10)
        c.drawImage(
            ImageReader(Image.fromarray(sim)),
            margin,
            margin + legend_h + 10,
            width=page_w - 2 * margin,
            height=img_h,
            preserveAspectRatio=True,
            anchor="n",
        )
        _draw_legend(c, items, number_of, rgb_of, margin, margin + legend_h - 2, "Threads")
        c.showPage()

    # ---- Page 2: color-filled numbered chart ----
    avail_h = page_h - 2 * margin - legend_h - 8 * MM
    scale = min((page_w - 2 * margin) / (pw_mm * MM), avail_h / (ph_mm * MM))
    chart_top = page_h - margin - 20

    def tx(x: float) -> float:
        return margin + (x - minx) * MM * scale

    def ty(y: float) -> float:
        return chart_top - (y - miny) * MM * scale

    c.setFillColorRGB(0, 0, 0)
    c.setFont("Helvetica-Bold", 14)
    c.drawString(margin, page_h - margin, "Stitch chart")

    # Fill largest first so small regions stay visible on top.
    for region in sorted(plan.regions, key=lambda r: -r.area_mm2):
        pts = [(tx(x), ty(y)) for x, y in region.outer]
        path_obj = c.beginPath()
        path_obj.moveTo(*pts[0])
        for pt in pts[1:]:
            path_obj.lineTo(*pt)
        path_obj.close()
        code = code_of_cluster.get(region.cluster_id)
        srgb = rgb_of.get(code) if code else None
        if srgb is not None:  # pale tint of the real thread colour so numbers read
            r, g, b = (0.45 * v / 255 + 0.55 for v in srgb)
            c.setFillColorRGB(r, g, b)
        else:  # fabric / unstitched
            c.setFillColorRGB(0.97, 0.96, 0.94)
        c.setStrokeColorRGB(0.55, 0.55, 0.55)
        c.setLineWidth(0.35)
        c.drawPath(path_obj, stroke=1, fill=1)

    # Numbers + subtle direction ticks only on regions large enough to read.
    c.setFont("Helvetica", 7)
    for region in plan.regions:
        code = code_of_cluster.get(region.cluster_id)
        if code is None:
            continue
        rxs = [x for x, _ in region.outer]
        rys = [y for _, y in region.outer]
        w_pt = (max(rxs) - min(rxs)) * MM * scale
        h_pt = (max(rys) - min(rys)) * MM * scale
        if min(w_pt, h_pt) < 12:
            continue
        cx = sum(rxs) / len(rxs)
        cy = sum(rys) / len(rys)
        if region.direction and region.direction.angle_deg is not None:
            ang = math.radians(region.direction.angle_deg)
            d = 3.0
            c.setStrokeColorRGB(0.6, 0.6, 0.6)
            c.setLineWidth(0.4)
            c.line(
                tx(cx - d * math.cos(ang)),
                ty(cy - d * math.sin(ang)),
                tx(cx + d * math.cos(ang)),
                ty(cy + d * math.sin(ang)),
            )
        c.setFillColorRGB(0, 0, 0)
        c.drawCentredString(tx(cx), ty(cy) - 3, str(number_of[code]))

    _draw_legend(c, items, number_of, rgb_of, margin, margin + legend_h - 2, "Thread legend")
    c.showPage()
    c.save()
    return ExportArtifact(kind=ExportKind.chart_pdf, ref=str(p))


def machine_file(plan: StitchPlan, path: str | Path, fmt: str = "pes") -> ExportArtifact:
    """Optional PES/DST via pyembroidery. Reports unavailable rather than failing."""
    kind = ExportKind.machine_dst if fmt == "dst" else ExportKind.machine_pes
    try:
        import pyembroidery
    except Exception as exc:  # noqa: BLE001
        return ExportArtifact(kind=kind, available=False, reason=f"pyembroidery unavailable: {exc}")

    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    pattern = pyembroidery.EmbPattern()
    for s in plan.stitches:
        pts = s.points
        if len(pts) < 2:
            pattern.add_stitch_absolute(pyembroidery.JUMP, pts[0][0] * 10, pts[0][1] * 10)
            continue
        pattern.add_stitch_absolute(pyembroidery.JUMP, pts[0][0] * 10, pts[0][1] * 10)
        for x, y in pts[1:]:
            pattern.add_stitch_absolute(pyembroidery.STITCH, x * 10, y * 10)
    pattern.end()
    try:
        pyembroidery.write(pattern, str(p))
    except Exception as exc:  # noqa: BLE001
        return ExportArtifact(kind=kind, available=False, reason=str(exc))
    return ExportArtifact(kind=kind, ref=str(p))


@register_stage("export")
def export_all(
    plan: StitchPlan,
    palette: PaletteResult,
    params: DerivedParams,
    strands: int,
    out_dir: str | Path,
    machine: str | None = None,
) -> list[ExportArtifact]:
    out = Path(out_dir)
    items = shopping_list(plan, palette, strands)
    artifacts = [
        chart_pdf(plan, items, out / "chart.pdf", palette, params),
        legend_csv(items, out / "legend.csv"),
        plan_json(plan, out / "plan.json"),
    ]
    if machine:
        artifacts.append(machine_file(plan, out / f"pattern.{machine}", machine))
    return artifacts
