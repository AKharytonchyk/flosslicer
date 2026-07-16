"""API routes. Story-specific slice/palette/region/export endpoints are added in
the US1+ phases; this scaffold exposes capability + catalog discovery and job
status, mapping library errors to HTTP status codes.
"""

from __future__ import annotations

from fastapi import APIRouter, File, HTTPException, Response, UploadFile
from pydantic import BaseModel

from ..capabilities import detect
from ..models.config import ClusterOverride, Overrides, RunConfig
from ..palettes.loader import available_catalogs
from .jobs import store
from .projects import Project
from .projects import store as projects


class ThreadOverrideBody(BaseModel):
    thread_code: str | None = None


class FabricBody(BaseModel):
    leave_as_fabric: bool = True


class StyleBody(BaseModel):
    fill_style: str | None = None
    render_mode: str | None = None


class DirectionBody(BaseModel):
    handle_deg: float | None = None

router = APIRouter(prefix="/api")


@router.get("/capabilities")
def get_capabilities() -> dict:
    """Detected host tier / device / assists. Never errors."""
    return detect().model_dump()


@router.get("/catalogs")
def get_catalogs() -> list[str]:
    return available_catalogs()


@router.get("/jobs/{job_id}")
def get_job(job_id: str) -> dict:
    job = store.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="unknown job")
    return {
        "status": job.status,
        "progress": job.progress,
        "stage": job.stage,
        "message": job.message,
    }


@router.post("/projects")
async def create_project(image: UploadFile = File(...)) -> dict:
    """Accept an uploaded image and start a project.

    The upload is cached at a stable content-addressed path so a saved project can
    reload its source later.
    """
    from ..image_io import UnsupportedImage, cache_image, load_rgb

    data = await image.read()
    try:
        path = cache_image(data, image.filename or "upload.png")
        rgb, source = load_rgb(path)
    except UnsupportedImage as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    proj = projects.create(rgb, source)
    return {"project_id": proj.id, "source": source.model_dump()}


def _ensure_enrich(proj: Project, config: RunConfig):
    """Run + cache the ML enrich artifacts for this project's enrich config."""
    from ..cache import hash_obj
    from ..pipeline.enrich import LoadedEnrich, load_artifacts, run_enrich

    key = hash_obj({"ref": proj.source.ref, "enrich": config.enrich.model_dump(mode="json")})
    if proj.enrich_loaded is None or proj.enrich_key != key:
        artifacts = run_enrich(proj.rgb, proj.source.ref, config.enrich)
        proj.enrich_loaded = load_artifacts(artifacts) if not artifacts.is_empty else LoadedEnrich()
        proj.enrich_key = key
    return proj.enrich_loaded


def _ensure_hierarchy(proj: Project, config: RunConfig):
    """Reuse the cached hierarchy unless a prep-affecting field changed."""
    from ..cache import hash_obj
    from ..pipeline.palette import build_hierarchy, prep_signature
    from ..pipeline.preprocess import preprocess

    loaded = _ensure_enrich(proj, config)
    key = hash_obj({"ref": proj.source.ref, **prep_signature(config)})
    if proj.hierarchy is None or proj.hierarchy_key != key:
        proj.pre = preprocess(proj.rgb, config, matte=loaded.matte)
        proj.hierarchy = build_hierarchy(proj.pre.lab, config)
        proj.hierarchy_key = key
    return proj.hierarchy


def _recut(proj: Project) -> dict:
    """Cut + snap at the project's current N/overrides using the cached hierarchy."""
    from ..palettes.loader import load_catalog
    from ..pipeline.palette import cut_and_snap

    cfg = proj.config
    proj.last = cut_and_snap(
        proj.hierarchy,
        cfg.target_colors,
        load_catalog(cfg.thread.catalog),
        cfg.overrides,
        cfg.target_colors,
        auto_background=cfg.auto_background,
    )
    return proj.last.result.model_dump()


@router.post("/projects/{pid}/slice/draft")
def slice_draft(pid: str, config: RunConfig) -> dict:
    """Synchronous draft slice through the palette stage (fast color path).

    The hierarchy is cached on the project: changing only N (or an override) reuses
    it and re-cuts instantly; changing size/thread rebuilds it.
    """
    from ..determinism import pin_threads

    proj = projects.get(pid)
    if proj is None:
        raise HTTPException(status_code=404, detail="unknown project")
    pin_threads()
    proj.config = _merged_config(proj, config)
    _ensure_hierarchy(proj, proj.config)
    return _recut(proj)


def _merged_config(proj: Project, config: RunConfig) -> RunConfig:
    """Preserve server-side overrides across a plain re-slice.

    The client's RunConfig carries no overrides, so an incoming config with none must
    not clobber a fabric/thread/region override the maker just set.
    """
    incoming: Overrides = config.overrides
    if proj.config is not None and not incoming.clusters and not incoming.regions:
        return config.model_copy(update={"overrides": proj.config.overrides})
    return config


def _set_cluster_override(proj: Project, cid: int, **fields) -> None:
    clusters = dict(proj.config.overrides.clusters)
    current = clusters.get(cid, ClusterOverride())
    clusters[cid] = current.model_copy(update=fields)
    new_overrides = proj.config.overrides.model_copy(update={"clusters": clusters})
    proj.config = proj.config.model_copy(update={"overrides": new_overrides})


@router.post("/projects/{pid}/palette/clusters/{cid}/thread")
def set_cluster_thread(pid: str, cid: int, body: ThreadOverrideBody) -> dict:
    proj = projects.get(pid)
    if proj is None or proj.hierarchy is None or proj.config is None:
        raise HTTPException(status_code=404, detail="no palette yet — run slice/draft")
    _set_cluster_override(proj, cid, thread_code=body.thread_code)
    return _recut(proj)


@router.post("/projects/{pid}/palette/clusters/{cid}/fabric")
def set_cluster_fabric(pid: str, cid: int, body: FabricBody) -> dict:
    proj = projects.get(pid)
    if proj is None or proj.hierarchy is None or proj.config is None:
        raise HTTPException(status_code=404, detail="no palette yet — run slice/draft")
    _set_cluster_override(proj, cid, leave_as_fabric=body.leave_as_fabric)
    return _recut(proj)


@router.get("/projects/{pid}/palette")
def get_palette(pid: str) -> dict:
    proj = projects.get(pid)
    if proj is None or proj.last is None:
        raise HTTPException(status_code=404, detail="no palette yet — run slice/draft")
    return proj.last.result.model_dump()


@router.get("/projects/{pid}/preview/flat")
def preview_flat(pid: str) -> Response:
    from io import BytesIO

    from PIL import Image

    from ..pipeline.render import quantized_rgb

    proj = projects.get(pid)
    if proj is None or proj.last is None:
        raise HTTPException(status_code=404, detail="no preview yet — run slice/draft")
    buf = BytesIO()
    Image.fromarray(quantized_rgb(proj.last)).save(buf, format="PNG")
    return Response(content=buf.getvalue(), media_type="image/png")


# ---- full slice (stitch plan) + region control (US3) ----

def _build_plan(proj: Project) -> dict:
    from ..pipeline.plan import build_plan

    proj.plan = build_plan(proj.pre, proj.last, proj.config, proj.enrich_loaded)
    total = sum(proj.plan.totals.values())
    return {
        "regions": len(proj.plan.regions),
        "stitches": total,
        "color_changes": proj.plan.color_changes,
        "distinct_count": proj.last.result.distinct_count,
    }


def _region_summary(r) -> dict:
    return {
        "id": r.id,
        "cluster_id": r.cluster_id,
        "area_mm2": round(r.area_mm2, 2),
        "fill_style": r.fill_style.kind.value if r.fill_style else None,
        "render_mode": r.render_mode.value,
        "direction_deg": round(r.direction.angle_deg, 1)
        if r.direction and r.direction.angle_deg is not None
        else None,
        "stitch_count": r.stitch_count,
    }


def _set_region_override(proj: Project, rid: int, **fields) -> None:
    from ..models.config import RegionOverride

    regions = dict(proj.config.overrides.regions)
    current = regions.get(rid, RegionOverride())
    regions[rid] = current.model_copy(update=fields)
    new_overrides = proj.config.overrides.model_copy(update={"regions": regions})
    proj.config = proj.config.model_copy(update={"overrides": new_overrides})


@router.post("/projects/{pid}/slice/full")
def slice_full(pid: str, config: RunConfig) -> dict:
    """Full slice: color plan + stitch plan (segment→order). Synchronous."""
    from ..determinism import pin_threads

    proj = projects.get(pid)
    if proj is None:
        raise HTTPException(status_code=404, detail="unknown project")
    pin_threads()
    proj.config = _merged_config(proj, config)
    _ensure_hierarchy(proj, proj.config)
    _recut(proj)
    return _build_plan(proj)


@router.get("/projects/{pid}/regions")
def get_regions(pid: str) -> list[dict]:
    proj = projects.get(pid)
    if proj is None or proj.plan is None:
        raise HTTPException(status_code=404, detail="no plan yet — run slice/full")
    return [_region_summary(r) for r in proj.plan.regions]


@router.get("/projects/{pid}/regions/{rid}")
def get_region(pid: str, rid: int) -> dict:
    proj = projects.get(pid)
    if proj is None or proj.plan is None:
        raise HTTPException(status_code=404, detail="no plan yet — run slice/full")
    region = next((r for r in proj.plan.regions if r.id == rid), None)
    if region is None:
        raise HTTPException(status_code=404, detail="unknown region")
    return region.model_dump()


@router.post("/projects/{pid}/regions/{rid}/style")
def set_region_style(pid: str, rid: int, body: StyleBody) -> dict:
    proj = projects.get(pid)
    if proj is None or proj.plan is None:
        raise HTTPException(status_code=404, detail="no plan yet — run slice/full")
    _set_region_override(proj, rid, fill_style=body.fill_style, render_mode=body.render_mode)
    _build_plan(proj)
    return {"regions": [_region_summary(r) for r in proj.plan.regions]}


@router.post("/projects/{pid}/regions/{rid}/direction")
def set_region_direction(pid: str, rid: int, body: DirectionBody) -> dict:
    proj = projects.get(pid)
    if proj is None or proj.plan is None:
        raise HTTPException(status_code=404, detail="no plan yet — run slice/full")
    _set_region_override(proj, rid, direction_handle_deg=body.handle_deg)
    _build_plan(proj)
    return {"regions": [_region_summary(r) for r in proj.plan.regions]}


_EXPORT_MEDIA = {
    "chart": ("chart.pdf", "application/pdf"),
    "legend": ("legend.csv", "text/csv"),
    "plan": ("plan.json", "application/json"),
    "machine_pes": ("pattern.pes", "application/octet-stream"),
    "machine_dst": ("pattern.dst", "application/octet-stream"),
}


@router.get("/projects/{pid}/export/{kind}")
def export_artifact(pid: str, kind: str):
    """Build the requested deliverable on demand and stream it (deterministic)."""
    import tempfile
    from pathlib import Path

    from fastapi.responses import FileResponse

    from ..pipeline.export import chart_pdf, legend_csv, machine_file, plan_json, shopping_list

    if kind not in _EXPORT_MEDIA:
        raise HTTPException(status_code=404, detail="unknown export kind")
    proj = projects.get(pid)
    if proj is None or proj.plan is None:
        raise HTTPException(status_code=404, detail="no plan yet — run slice/full")

    items = shopping_list(proj.plan, proj.last.result, proj.config.thread.strands)
    filename, media = _EXPORT_MEDIA[kind]
    tmp = Path(tempfile.mkdtemp()) / filename

    if kind == "chart":
        chart_pdf(proj.plan, items, tmp, proj.last.result, proj.pre.params)
    elif kind == "legend":
        legend_csv(items, tmp)
    elif kind == "plan":
        plan_json(proj.plan, tmp)
    else:  # machine_pes / machine_dst
        fmt = "dst" if kind == "machine_dst" else "pes"
        art = machine_file(proj.plan, tmp, fmt)
        if not art.available:
            raise HTTPException(status_code=409, detail=art.reason or "machine export unavailable")

    return FileResponse(str(tmp), media_type=media, filename=filename)


@router.get("/projects/{pid}/preview/simulation")
def preview_simulation(pid: str) -> Response:
    from io import BytesIO

    from PIL import Image

    from ..pipeline.render import simulate

    proj = projects.get(pid)
    if proj is None or proj.plan is None:
        raise HTTPException(status_code=404, detail="no plan yet — run slice/full")
    code_to_rgb = {
        c.effective_thread.code: c.effective_thread.srgb
        for c in proj.last.result.clusters
        if c.effective_thread is not None
    }
    buf = BytesIO()
    Image.fromarray(simulate(proj.plan, proj.pre.params, code_to_rgb)).save(buf, format="PNG")
    return Response(content=buf.getvalue(), media_type="image/png")


# ---- save / open / regenerate (US5) ----

@router.get("/projects/{pid}/project.floss")
def download_project(pid: str) -> Response:
    from ..project import ProjectFile, _split_ref

    proj = projects.get(pid)
    if proj is None or proj.config is None:
        raise HTTPException(status_code=404, detail="nothing to save — run a slice first")
    src_path, src_hash = _split_ref(proj.source.ref)
    pf = ProjectFile(source_path=src_path, source_hash=src_hash, config=proj.config)
    return Response(
        content=pf.model_dump_json(indent=2),
        media_type="application/json",
        headers={"content-disposition": "attachment; filename=project.floss"},
    )


@router.post("/projects/open")
async def open_project(file: UploadFile = File(...)) -> dict:
    from ..determinism import pin_threads
    from ..image_io import UnsupportedImage, load_rgb
    from ..project import ProjectFile

    data = await file.read()
    try:
        pf = ProjectFile.model_validate_json(data)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=f"invalid project file: {exc}") from exc
    try:
        rgb, source = load_rgb(pf.source_path)
    except UnsupportedImage as exc:
        raise HTTPException(status_code=400, detail=f"cannot open source image: {exc}") from exc

    pin_threads()
    proj = projects.create(rgb, source)
    proj.config = pf.config
    _ensure_hierarchy(proj, proj.config)
    _recut(proj)
    summary = _build_plan(proj)
    return {"project_id": proj.id, "source": source.model_dump(), **summary}


@router.post("/projects/{pid}/regenerate")
def regenerate_project(pid: str) -> dict:
    """Re-run the full slice from the saved config (proves reproducibility)."""
    from ..determinism import pin_threads

    proj = projects.get(pid)
    if proj is None or proj.config is None:
        raise HTTPException(status_code=404, detail="unknown project")
    pin_threads()
    _ensure_hierarchy(proj, proj.config)
    _recut(proj)
    return _build_plan(proj)
