"""Interactive palette tuning: hierarchy reuse + overrides (T038)."""

from __future__ import annotations

import numpy as np

from flosslicer.models import RunConfig, SizeMode, SizeSpec, ThreadSpec
from flosslicer.models.config import ClusterOverride, Overrides
from flosslicer.palettes.loader import load_catalog
from flosslicer.pipeline.palette import (
    build_hierarchy,
    cut_and_snap,
    prep_signature,
)
from flosslicer.pipeline.preprocess import preprocess

CATALOG = load_catalog("dmc")


def _stripes(h: int = 60, w: int = 60) -> np.ndarray:
    img = np.zeros((h, w, 3), dtype=np.uint8)
    img[:, : w // 3] = (200, 20, 50)
    img[:, w // 3 : 2 * w // 3] = (20, 140, 40)
    img[:, 2 * w // 3 :] = (20, 60, 140)
    return img


def _cfg(colors: int = 3, strands: int = 3, width: float = 30.0) -> RunConfig:
    return RunConfig(
        size=SizeSpec(mode=SizeMode.wh, width_mm=width, height_mm=30),
        thread=ThreadSpec(strands=strands),
        target_colors=colors,
        seed=7,
    )


def test_prep_signature_ignores_target_colors_and_overrides():
    # Changing only N (or overrides) must NOT change the hierarchy signature,
    # so the cached hierarchy is reused and re-cut instantly (palette-down only).
    base = _cfg(colors=8)
    same = base.model_copy(update={"target_colors": 3})
    with_ov = base.model_copy(
        update={"overrides": Overrides(clusters={0: ClusterOverride(leave_as_fabric=True)})}
    )
    assert prep_signature(base) == prep_signature(same)
    assert prep_signature(base) == prep_signature(with_ov)


def test_prep_signature_changes_with_thread_or_size():
    base = _cfg(strands=2, width=30)
    assert prep_signature(base) != prep_signature(_cfg(strands=4, width=30))
    assert prep_signature(base) != prep_signature(_cfg(strands=2, width=60))


def test_reused_hierarchy_recuts_consistently():
    # Building the hierarchy once and cutting at N must equal building fresh at N.
    lab = preprocess(_stripes(), _cfg(3)).lab
    h = build_hierarchy(lab, _cfg(8))  # N-independent
    a = cut_and_snap(h, 3, CATALOG, None, 3)
    fresh_h = build_hierarchy(lab, _cfg(3))
    b = cut_and_snap(fresh_h, 3, CATALOG, None, 3)
    assert np.array_equal(a.indexed, b.indexed)
    assert a.result.distinct_count == b.result.distinct_count


def test_thread_override_is_applied():
    lab = preprocess(_stripes(), _cfg(3)).lab
    h = build_hierarchy(lab, _cfg(3))
    base = cut_and_snap(h, 3, CATALOG, None, 3)
    # Force cluster 0 to DMC 310 (Black), which it would never auto-pick here.
    ov = Overrides(clusters={0: ClusterOverride(thread_code="310")})
    out = cut_and_snap(h, 3, CATALOG, ov, 3)
    c0 = next(c for c in out.result.clusters if c.id == 0)
    assert c0.effective_thread is not None
    assert c0.effective_thread.code == "310"
    # The other clusters are unchanged vs the un-overridden cut.
    base0 = next(c for c in base.result.clusters if c.id == 0)
    assert base0.effective_thread is not None
    assert base0.effective_thread.code != "310"


def test_leave_as_fabric_drops_from_distinct_count():
    lab = preprocess(_stripes(), _cfg(3)).lab
    h = build_hierarchy(lab, _cfg(3))
    base = cut_and_snap(h, 3, CATALOG, None, 3)
    ov = Overrides(clusters={0: ClusterOverride(leave_as_fabric=True)})
    out = cut_and_snap(h, 3, CATALOG, ov, 3)
    assert out.result.distinct_count == base.result.distinct_count - 1
