"""Contract validation for the frozen models (T013)."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from flosslicer.models import (
    PaletteCluster,
    RunConfig,
    SizeMode,
    SizeSpec,
    ThreadColor,
    ThreadSpec,
)


def _run_config(**overrides) -> RunConfig:
    base = dict(
        size=SizeSpec(mode=SizeMode.wh, width_mm=150, height_mm=150),
        thread=ThreadSpec(catalog="dmc", strands=2),
        target_colors=12,
        seed=7,
    )
    base.update(overrides)
    return RunConfig(**base)


def test_valid_run_config_builds():
    cfg = _run_config()
    assert cfg.target_colors == 12
    assert cfg.size.extent_mm == (150, 150)


def test_size_wh_requires_both_dimensions():
    with pytest.raises(ValidationError):
        SizeSpec(mode=SizeMode.wh, width_mm=150)  # missing height


def test_size_hoop_requires_diameter_and_is_square():
    with pytest.raises(ValidationError):
        SizeSpec(mode=SizeMode.hoop)
    hoop = SizeSpec(mode=SizeMode.hoop, hoop_diameter_mm=120)
    assert hoop.extent_mm == (120, 120)


def test_thread_strands_bounds():
    with pytest.raises(ValidationError):
        ThreadSpec(strands=0)
    with pytest.raises(ValidationError):
        ThreadSpec(strands=7)


def test_target_colors_bounds():
    with pytest.raises(ValidationError):
        _run_config(target_colors=1)
    with pytest.raises(ValidationError):
        _run_config(target_colors=65)


def test_contracts_are_frozen():
    cfg = _run_config()
    with pytest.raises(ValidationError):
        cfg.target_colors = 8  # frozen


def test_cluster_effective_thread_prefers_override_and_respects_fabric():
    t = ThreadColor(code="310", name="Black", srgb=(0, 0, 0), lab=(0.0, 0.0, 0.0))
    o = ThreadColor(code="666", name="Bright Red", srgb=(227, 29, 66), lab=(50.0, 70.0, 40.0))
    c = PaletteCluster(id=0, lab_centroid=(10, 0, 0), coverage=0.5, thread=t, thread_override=o)
    assert c.effective_thread.code == "666"
    fabric = PaletteCluster(
        id=1, lab_centroid=(90, 0, 0), coverage=0.2, thread=t, leave_as_fabric=True
    )
    assert fabric.effective_thread is None
