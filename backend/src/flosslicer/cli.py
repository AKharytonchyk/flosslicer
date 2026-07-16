"""Typer CLI — the primary driver of the library and the completeness gate.

Global options thread through the single seed, catalog, and cache dir. Stage
commands (`palette`, `slice`, per-stage isolation) are added as the pipeline is
implemented (US1+); this scaffold ships `capabilities`, `version`, `catalogs`, and
the `stage` dispatcher.
"""

from __future__ import annotations

import json as _json
from dataclasses import dataclass

import typer

from . import __version__
from .capabilities import detect
from .models.config import (
    ClusterOverride,
    DirectionMode,
    EnrichConfig,
    MatteMode,
    ModelVariant,
    Overrides,
    RunConfig,
    SizeMode,
    SizeSpec,
    SliceMode,
    ThreadSpec,
)
from .palettes.loader import available_catalogs
from .runner import STAGE_ORDER, is_registered

app = typer.Typer(add_completion=False, help="A slicer for hand embroidery.")


@dataclass
class GlobalOpts:
    seed: int = 0
    catalog: str = "dmc"
    cache_dir: str | None = None
    as_json: bool = False


@app.callback()
def _main(
    ctx: typer.Context,
    seed: int = typer.Option(0, "--seed", help="Single seed driving all randomness."),
    catalog: str = typer.Option("dmc", "--catalog", help="Thread catalog."),
    cache_dir: str = typer.Option(None, "--cache-dir", help="Stage cache directory."),
    as_json: bool = typer.Option(False, "--json", help="Machine-readable output."),
) -> None:
    ctx.obj = GlobalOpts(seed=seed, catalog=catalog, cache_dir=cache_dir, as_json=as_json)


def _load_stages() -> None:
    """Import stage modules so they register with the runner (triggers heavy deps)."""
    from .pipeline import palette as _p  # noqa: F401
    from .pipeline import preprocess as _pp  # noqa: F401


def _build_config(
    width: float | None,
    height: float | None,
    hoop: float | None,
    strands: int,
    colors: int,
    seed: int,
    catalog: str,
    mode: SliceMode,
) -> RunConfig:
    if hoop is not None:
        size = SizeSpec(mode=SizeMode.hoop, hoop_diameter_mm=hoop)
    elif width is not None and height is not None:
        size = SizeSpec(mode=SizeMode.wh, width_mm=width, height_mm=height)
    else:
        raise typer.BadParameter("provide --width and --height, or --hoop")
    return RunConfig(
        size=size,
        thread=ThreadSpec(catalog=catalog, strands=strands),
        target_colors=colors,
        seed=seed,
        mode=mode,
        direction_mode=DirectionMode.simple,
    )


def _build_enrich(
    matte: str, mask: str | None, semantic: bool, depth: bool, variant: str
) -> EnrichConfig:
    return EnrichConfig(
        matte=MatteMode(matte),
        manual_mask_ref=mask,
        semantic=semantic,
        depth=depth,
        model_variant=ModelVariant(variant),
    )


def _parse_overrides(set_thread: list[str] | None, fabric: list[int] | None) -> Overrides:
    clusters: dict[int, ClusterOverride] = {}
    for item in set_thread or []:
        if "=" not in item:
            raise typer.BadParameter(f"--set-thread expects CID=CODE, got {item!r}")
        cid_s, code = item.split("=", 1)
        cid = int(cid_s)
        clusters[cid] = clusters.get(cid, ClusterOverride()).model_copy(
            update={"thread_code": code}
        )
    for cid in fabric or []:
        clusters[cid] = clusters.get(cid, ClusterOverride()).model_copy(
            update={"leave_as_fabric": True}
        )
    return Overrides(clusters=clusters)


@app.command()
def version() -> None:
    """Print the flosslicer version."""
    typer.echo(__version__)


@app.command()
def capabilities(ctx: typer.Context) -> None:
    """Show the detected host tier, device, and available assists."""
    caps = detect()
    if ctx.obj and ctx.obj.as_json:
        typer.echo(caps.model_dump_json(indent=2))
        return
    typer.echo(f"tier:          {caps.tier}")
    typer.echo(f"device:        {caps.device}")
    typer.echo(f"ml_available:  {caps.ml_available}")
    typer.echo(f"model_variant: {caps.model_variant}")
    typer.echo(f"assists:       matte={caps.features.matte} "
               f"semantic={caps.features.semantic} depth={caps.features.depth}")


@app.command()
def catalogs(ctx: typer.Context) -> None:
    """List available thread catalogs."""
    names = available_catalogs()
    if ctx.obj and ctx.obj.as_json:
        typer.echo(_json.dumps(names))
        return
    for n in names:
        typer.echo(n)


@app.command()
def stage(name: str) -> None:
    """Run a single pipeline stage in isolation (added per stage as implemented)."""
    if name not in STAGE_ORDER:
        typer.echo(f"unknown stage: {name!r}; expected one of {', '.join(STAGE_ORDER)}", err=True)
        raise typer.Exit(code=2)
    _load_stages()
    if not is_registered(name):
        typer.echo(f"stage {name!r} is not implemented yet", err=True)
        raise typer.Exit(code=3)
    typer.echo(f"stage {name!r} is registered")


@app.command()
def palette(
    ctx: typer.Context,
    image: str = typer.Argument(..., help="Path to the source image."),
    colors: int = typer.Option(..., "--colors", "-n", help="Target palette size N (2..64)."),
    strands: int = typer.Option(2, "--strands", help="Thread strand count (1..6)."),
    width: float = typer.Option(None, "--width", help="Finished width (mm)."),
    height: float = typer.Option(None, "--height", help="Finished height (mm)."),
    hoop: float = typer.Option(None, "--hoop", help="Hoop diameter (mm)."),
    set_thread: list[str] = typer.Option(
        None, "--set-thread", help="Override a cluster's thread as CID=CODE (repeatable)."
    ),
    fabric: list[int] = typer.Option(
        None, "--fabric", help="Mark a cluster as leave-as-fabric (repeatable)."
    ),
) -> None:
    """Fast color path: reduce to N threads and print the shopping list."""
    from .determinism import pin_threads
    from .image_io import UnsupportedImage, load_rgb
    from .palettes.loader import load_catalog
    from .pipeline.palette import build_palette, match_quality
    from .pipeline.preprocess import preprocess

    pin_threads()
    catalog = ctx.obj.catalog if ctx.obj else "dmc"
    seed = ctx.obj.seed if ctx.obj else 0
    as_json = ctx.obj.as_json if ctx.obj else False

    try:
        rgb, _ = load_rgb(image)
    except UnsupportedImage as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=2) from exc

    cfg = _build_config(width, height, hoop, strands, colors, seed, catalog, SliceMode.draft)
    cfg = cfg.model_copy(update={"overrides": _parse_overrides(set_thread, fabric)})
    pre = preprocess(rgb, cfg)
    out = build_palette(pre.lab, cfg, load_catalog(catalog))
    res = out.result

    if as_json:
        typer.echo(res.model_dump_json(indent=2))
        return

    typer.echo(f"distinct {res.distinct_count} / requested {res.requested_n} threads")
    for c in sorted(res.clusters, key=lambda c: c.coverage, reverse=True):
        t = c.effective_thread
        if t is None:
            typer.echo(f"  {'fabric':<6} {'(leave unstitched)':<24} {c.coverage * 100:5.1f}%")
        else:
            de = c.match_delta_e if c.match_delta_e is not None else 0.0
            typer.echo(
                f"  {t.code:<6} {t.name[:24]:<24} {c.coverage * 100:5.1f}%  "
                f"ΔE {de:4.1f} ({match_quality(c.match_delta_e)})"
            )


@app.command()
def slice(  # noqa: A001 - CLI verb
    ctx: typer.Context,
    image: str = typer.Argument(..., help="Path to the source image."),
    colors: int = typer.Option(..., "--colors", "-n", help="Target palette size N (2..64)."),
    strands: int = typer.Option(2, "--strands", help="Thread strand count (1..6)."),
    width: float = typer.Option(None, "--width", help="Finished width (mm)."),
    height: float = typer.Option(None, "--height", help="Finished height (mm)."),
    hoop: float = typer.Option(None, "--hoop", help="Hoop diameter (mm)."),
    direction: str = typer.Option("simple", "--direction", help="Direction: simple|flow."),
    enrich_matte: str = typer.Option("off", "--enrich-matte", help="Matte: off|auto|manual."),
    mask: str = typer.Option(None, "--mask", help="Manual matte mask path."),
    enrich_semantic: bool = typer.Option(False, "--enrich-semantic", help="Auto-label areas."),
    enrich_depth: bool = typer.Option(False, "--enrich-depth", help="Form-following depth."),
    model_variant: str = typer.Option("small", "--model-variant", help="ML model: full|small."),
    keep_background: bool = typer.Option(
        False, "--keep-background", help="Stitch the flat surround instead of leaving it as fabric."
    ),
    draft: bool = typer.Option(False, "--draft", help="Palette-only draft (no stitch plan)."),
    out: str = typer.Option("out", "--out", help="Output directory."),
) -> None:
    """Full slice: color plan + stitch plan. Writes palette.json, flat.png, and
    (unless --draft) plan.json + simulation.png. With --json, prints a region inspector.
    """
    from pathlib import Path

    from .determinism import pin_threads
    from .image_io import UnsupportedImage, load_rgb, save_png
    from .palettes.loader import load_catalog
    from .pipeline.enrich import load_artifacts, run_enrich
    from .pipeline.export import chart_pdf, legend_csv, shopping_list
    from .pipeline.palette import build_palette
    from .pipeline.plan import build_plan
    from .pipeline.preprocess import preprocess
    from .pipeline.render import quantized_rgb, simulate

    pin_threads()
    catalog = ctx.obj.catalog if ctx.obj else "dmc"
    seed = ctx.obj.seed if ctx.obj else 0
    as_json = ctx.obj.as_json if ctx.obj else False

    try:
        rgb, source = load_rgb(image)
    except UnsupportedImage as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=2) from exc

    mode = SliceMode.draft if draft else SliceMode.full
    cfg = _build_config(width, height, hoop, strands, colors, seed, catalog, mode)
    enrich_cfg = _build_enrich(enrich_matte, mask, enrich_semantic, enrich_depth, model_variant)
    cfg = cfg.model_copy(
        update={
            "direction_mode": DirectionMode(direction),
            "enrich": enrich_cfg,
            "auto_background": not keep_background,
        }
    )
    loaded = load_artifacts(run_enrich(rgb, source.ref, cfg.enrich))
    if cfg.enrich.any_enabled:
        active = [k for k, v in loaded.__dict__.items() if v is not None]
        typer.echo(f"enrich active: {active or 'fallback'}")
    pre = preprocess(rgb, cfg, matte=loaded.matte)
    palette_out = build_palette(pre.lab, cfg, load_catalog(catalog))

    out_dir = Path(out)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "palette.json").write_text(palette_out.result.model_dump_json(indent=2))
    save_png(quantized_rgb(palette_out), out_dir / "flat.png")

    r = palette_out.result
    typer.echo(f"grid {pre.params.grid_w}x{pre.params.grid_h}px  w≈{pre.params.w_mm:.2f}mm (est)")
    typer.echo(f"distinct {r.distinct_count} / requested {r.requested_n} threads")

    if draft:
        typer.echo(f"wrote {out_dir / 'palette.json'} and {out_dir / 'flat.png'} (draft)")
        return

    plan = build_plan(pre, palette_out, cfg, loaded)
    code_to_rgb = {
        c.effective_thread.code: c.effective_thread.srgb
        for c in r.clusters
        if c.effective_thread is not None
    }
    save_png(simulate(plan, pre.params, code_to_rgb), out_dir / "simulation.png")
    items = shopping_list(plan, palette_out.result, cfg.thread.strands)
    chart_pdf(plan, items, out_dir / "chart.pdf", palette_out.result, pre.params)
    legend_csv(items, out_dir / "legend.csv")
    (out_dir / "plan.json").write_text(plan.model_dump_json())

    total_stitches = sum(plan.totals.values())
    typer.echo(
        f"regions {len(plan.regions)}  stitches {total_stitches}  "
        f"color-changes {plan.color_changes}"
    )
    typer.echo(f"wrote plan.json, flat.png, simulation.png, chart.pdf, legend.csv → {out_dir}")

    if as_json:
        rows = [
            {
                "id": rg.id,
                "cluster_id": rg.cluster_id,
                "area_mm2": round(rg.area_mm2, 2),
                "fill_style": rg.fill_style.kind.value if rg.fill_style else None,
                "direction_deg": round(rg.direction.angle_deg, 1)
                if rg.direction and rg.direction.angle_deg is not None
                else None,
                "stitch_count": rg.stitch_count,
            }
            for rg in plan.regions
        ]
        typer.echo(_json.dumps(rows, indent=2))


@app.command()
def export(
    ctx: typer.Context,
    image: str = typer.Argument(..., help="Path to the source image."),
    colors: int = typer.Option(..., "--colors", "-n", help="Target palette size N (2..64)."),
    strands: int = typer.Option(2, "--strands", help="Thread strand count (1..6)."),
    width: float = typer.Option(None, "--width", help="Finished width (mm)."),
    height: float = typer.Option(None, "--height", help="Finished height (mm)."),
    hoop: float = typer.Option(None, "--hoop", help="Hoop diameter (mm)."),
    machine: str = typer.Option(None, "--machine", help="Also write a machine file: pes|dst."),
    out: str = typer.Option("out", "--out", help="Output directory."),
) -> None:
    """Produce the deliverables: chart PDF, thread legend, plan JSON (+ optional machine)."""
    from pathlib import Path

    from .determinism import pin_threads
    from .image_io import UnsupportedImage, load_rgb
    from .palettes.loader import load_catalog
    from .pipeline.export import export_all
    from .pipeline.palette import build_palette
    from .pipeline.plan import build_plan
    from .pipeline.preprocess import preprocess

    pin_threads()
    catalog = ctx.obj.catalog if ctx.obj else "dmc"
    seed = ctx.obj.seed if ctx.obj else 0
    try:
        rgb, _ = load_rgb(image)
    except UnsupportedImage as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=2) from exc

    cfg = _build_config(width, height, hoop, strands, colors, seed, catalog, SliceMode.full)
    pre = preprocess(rgb, cfg)
    palette_out = build_palette(pre.lab, cfg, load_catalog(catalog))
    plan = build_plan(pre, palette_out, cfg)
    artifacts = export_all(plan, palette_out.result, pre.params, strands, Path(out), machine)

    for a in artifacts:
        if a.available:
            typer.echo(f"  ✓ {a.kind.value}: {a.ref}")
        else:
            typer.echo(f"  ✗ {a.kind.value}: unavailable ({a.reason})")


project_app = typer.Typer(help="Save, open, and regenerate projects.")
app.add_typer(project_app, name="project")


@project_app.command("save")
def project_save(
    ctx: typer.Context,
    image: str = typer.Argument(..., help="Path to the source image."),
    colors: int = typer.Option(..., "--colors", "-n", help="Target palette size N."),
    strands: int = typer.Option(2, "--strands", help="Thread strand count (1..6)."),
    width: float = typer.Option(None, "--width", help="Finished width (mm)."),
    height: float = typer.Option(None, "--height", help="Finished height (mm)."),
    hoop: float = typer.Option(None, "--hoop", help="Hoop diameter (mm)."),
    to: str = typer.Option(..., "--to", help="Project file to write (.floss)."),
) -> None:
    """Save a project (image ref + settings + seed) to a .floss file."""
    from .image_io import UnsupportedImage, load_rgb
    from .project import save_project

    catalog = ctx.obj.catalog if ctx.obj else "dmc"
    seed = ctx.obj.seed if ctx.obj else 0
    try:
        _, source = load_rgb(image)
    except UnsupportedImage as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=2) from exc
    cfg = _build_config(width, height, hoop, strands, colors, seed, catalog, SliceMode.full)
    path = save_project(source, cfg, to)
    typer.echo(f"saved {path}")


@project_app.command("open")
def project_open(file: str = typer.Argument(..., help="Project .floss file.")) -> None:
    """Print a saved project's settings."""
    from .project import load_project

    pf = load_project(file)
    typer.echo(pf.model_dump_json(indent=2))


@project_app.command("regenerate")
def project_regenerate(
    file: str = typer.Argument(..., help="Project .floss file."),
    out: str = typer.Option("out", "--out", help="Output directory."),
) -> None:
    """Regenerate the StitchPlan from a saved project (byte-identical)."""
    from pathlib import Path

    from .determinism import pin_threads
    from .project import regenerate

    pin_threads()
    plan = regenerate(file)
    out_dir = Path(out)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "plan.json").write_text(plan.model_dump_json())
    typer.echo(
        f"regenerated regions {len(plan.regions)} stitches {sum(plan.totals.values())} "
        f"→ {out_dir / 'plan.json'}"
    )


if __name__ == "__main__":
    app()
