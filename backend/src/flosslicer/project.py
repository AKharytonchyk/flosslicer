"""Project save / open / regenerate (Constitution Principle V).

A project file captures the source image reference (path + content hash), the full
RunConfig (including overrides and the seed), any frozen enrich artifact refs, and a
schema version. Reopening + regenerating replays the deterministic pipeline to
reproduce a byte-for-byte identical StitchPlan.
"""

from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel

from .image_io import load_rgb
from .models.config import RunConfig
from .models.geometry import StitchPlan
from .models.image import SourceImage

SCHEMA_VERSION = 1


class ProjectFile(BaseModel):
    schema_version: int = SCHEMA_VERSION
    source_path: str
    source_hash: str
    config: RunConfig
    enrich_artifacts: dict[str, str] = {}  # frozen artifact refs (none in the classical core)


def _split_ref(ref: str) -> tuple[str, str]:
    path, _, digest = ref.rpartition("#")
    return (path or ref, digest)


def save_project(source: SourceImage, config: RunConfig, path: str | Path) -> Path:
    src_path, src_hash = _split_ref(source.ref)
    pf = ProjectFile(source_path=src_path, source_hash=src_hash, config=config)
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(pf.model_dump_json(indent=2))
    return p


def load_project(path: str | Path) -> ProjectFile:
    return ProjectFile.model_validate_json(Path(path).read_text())


def regenerate(path: str | Path) -> StitchPlan:
    """Reload a saved project and regenerate its StitchPlan (byte-identical)."""
    # Imported here so `project` stays importable without the heavy CV stack.
    from .palettes.loader import load_catalog
    from .pipeline.palette import build_palette
    from .pipeline.plan import build_plan
    from .pipeline.preprocess import preprocess

    pf = load_project(path)
    rgb, source = load_rgb(pf.source_path)
    _, current_hash = _split_ref(source.ref)
    if pf.source_hash and current_hash and pf.source_hash != current_hash:
        raise ValueError(
            f"source image changed since save (hash {current_hash} != {pf.source_hash})"
        )
    pre = preprocess(rgb, pf.config)
    palette_out = build_palette(pre.lab, pf.config, load_catalog(pf.config.thread.catalog))
    return build_plan(pre, palette_out, pf.config)
