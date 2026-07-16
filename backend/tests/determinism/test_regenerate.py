"""Save → reopen → regenerate reproduces an identical plan (SC-005, T082)."""

from __future__ import annotations

import pytest

from flosslicer.image_io import load_rgb
from flosslicer.models import RunConfig, SizeMode, SizeSpec, ThreadSpec
from flosslicer.palettes.loader import load_catalog
from flosslicer.pipeline.palette import build_palette
from flosslicer.pipeline.plan import build_plan
from flosslicer.pipeline.preprocess import preprocess
from flosslicer.project import load_project, regenerate, save_project

FIXTURE = "tests/fixtures/flower.png"


def _cfg(seed: int = 7) -> RunConfig:
    return RunConfig(
        size=SizeSpec(mode=SizeMode.wh, width_mm=100, height_mm=100),
        thread=ThreadSpec(strands=2),
        target_colors=6,
        seed=seed,
        mode="full",
    )


def test_save_roundtrip(tmp_path):
    _, source = load_rgb(FIXTURE)
    cfg = _cfg()
    path = save_project(source, cfg, tmp_path / "p.floss")
    pf = load_project(path)
    assert pf.config.target_colors == 6
    assert pf.config.seed == 7
    assert pf.source_path.endswith("flower.png")


def test_regenerate_matches_original(tmp_path):
    cfg = _cfg()
    rgb, source = load_rgb(FIXTURE)
    pre = preprocess(rgb, cfg)
    pal = build_palette(pre.lab, cfg, load_catalog("dmc"))
    original = build_plan(pre, pal, cfg).model_dump_json()

    path = save_project(source, cfg, tmp_path / "p.floss")
    regenerated = regenerate(path).model_dump_json()
    assert regenerated == original


def test_regenerate_detects_changed_source(tmp_path):
    _, source = load_rgb(FIXTURE)
    # Corrupt the stored hash so the guard trips.
    tampered = source.model_copy(update={"ref": f"{FIXTURE}#deadbeef"})
    path = save_project(tampered, _cfg(), tmp_path / "p.floss")
    with pytest.raises(ValueError):
        regenerate(path)
