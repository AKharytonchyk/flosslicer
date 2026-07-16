"""Palette stage: monotone hierarchy, DMC snapping, honest distinct count (T030)."""

from __future__ import annotations

import numpy as np

from flosslicer.models import RunConfig, SizeMode, SizeSpec, ThreadSpec
from flosslicer.palettes.loader import load_catalog
from flosslicer.pipeline.palette import (
    build_hierarchy,
    build_palette,
    cut_and_snap,
    cut_labels,
)
from flosslicer.pipeline.preprocess import preprocess

CATALOG = load_catalog("dmc")


def _stripes(h: int = 60, w: int = 60) -> np.ndarray:
    img = np.zeros((h, w, 3), dtype=np.uint8)
    img[:, : w // 3] = (200, 20, 50)  # red
    img[:, w // 3 : 2 * w // 3] = (20, 140, 40)  # green
    img[:, 2 * w // 3 :] = (20, 60, 140)  # blue
    return img


def _cfg(colors: int = 3, **kw) -> RunConfig:
    base = dict(
        size=SizeSpec(mode=SizeMode.wh, width_mm=30, height_mm=30),
        thread=ThreadSpec(strands=3),
        target_colors=colors,
        seed=7,
    )
    base.update(kw)
    return RunConfig(**base)


def _lab():
    return preprocess(_stripes(), _cfg()).lab


def test_three_colors_snap_to_three_distinct_threads():
    out = build_palette(_lab(), _cfg(3), CATALOG)
    res = out.result
    assert res.requested_n == 3
    assert res.distinct_count == 3
    assert all(c.effective_thread is not None for c in res.clusters)


def test_coverage_sums_to_one():
    out = build_palette(_lab(), _cfg(3), CATALOG)
    total = sum(c.coverage for c in out.result.clusters)
    assert abs(total - 1.0) < 1e-6


def test_distinct_count_never_exceeds_request():
    # Asking for more colors than the image holds must report fewer DISTINCT threads.
    out = build_palette(_lab(), _cfg(8), CATALOG)
    assert out.result.requested_n == 8
    assert out.result.distinct_count <= 8  # never inflated to hit the request
    assert out.result.distinct_count < 8  # image has ~3 colors (+ edge blends) → fewer


def test_cut_is_monotone():
    h = build_hierarchy(_lab(), _cfg(3))
    lab3 = cut_labels(h, 3)
    lab2 = cut_labels(h, 2)
    # The 2-cut must be a coarsening of the 3-cut: leaves sharing a cluster at N=3
    # still share one at N=2.
    m = len(lab3)
    for i in range(m):
        for j in range(i + 1, m):
            if lab3[i] == lab3[j]:
                assert lab2[i] == lab2[j]
    assert lab2.max() + 1 <= 2
    assert lab3.max() + 1 <= 3


def test_indexed_shape_and_determinism():
    lab = _lab()
    a = build_palette(lab, _cfg(3), CATALOG)
    b = build_palette(lab, _cfg(3), CATALOG)
    assert a.indexed.shape == lab.shape[:2]
    assert np.array_equal(a.indexed, b.indexed)
    assert a.result.distinct_count == b.result.distinct_count


def _brown_bg_with_subject() -> np.ndarray:
    img = np.full((60, 60, 3), (92, 62, 40), dtype=np.uint8)  # brown surround
    img[22:38, 22:38] = (200, 30, 45)  # red subject in the middle
    return img


def test_auto_background_masks_the_border_surround():
    cfg = _cfg(2)  # auto_background defaults True
    out = build_palette(preprocess(_brown_bg_with_subject(), cfg).lab, cfg, CATALOG)
    m = out.background_mask
    assert m is not None
    h, w = m.shape
    assert m[0, 0] and m[-1, -1]  # corners are the surround
    assert not m[h // 2, w // 2]  # the subject center is NOT background
    # It's spatial, not a global color flag.
    assert not any(c.leave_as_fabric for c in out.result.clusters)


def test_auto_background_off_no_mask():
    cfg = _cfg(2).model_copy(update={"auto_background": False})
    out = build_palette(preprocess(_brown_bg_with_subject(), cfg).lab, cfg, CATALOG)
    assert out.background_mask is None


def test_same_color_inside_subject_stays_stitched():
    # Brown surround + red ring + a brown center enclosed by the ring. The inner brown
    # matches the background hue but is NOT border-connected, so it must stay stitched.
    img = np.full((60, 60, 3), (92, 62, 40), dtype=np.uint8)  # brown
    img[14:46, 14:46] = (200, 30, 45)  # red ring
    img[24:36, 24:36] = (92, 62, 40)  # inner brown (same as surround)
    cfg = _cfg(2)
    out = build_palette(preprocess(img, cfg).lab, cfg, CATALOG)
    m = out.background_mask
    assert m is not None
    h, w = m.shape
    assert m[0, 0]  # outer brown → background
    assert not m[h // 2, w // 2]  # enclosed inner brown → stitched, not background


def test_leave_as_fabric_excludes_cluster():
    from flosslicer.models.config import ClusterOverride, Overrides

    h = build_hierarchy(_lab(), _cfg(3))
    ov = Overrides(clusters={0: ClusterOverride(leave_as_fabric=True)})
    out = cut_and_snap(h, 3, CATALOG, ov, 3)
    fabric = [c for c in out.result.clusters if c.leave_as_fabric]
    assert len(fabric) == 1
    assert fabric[0].effective_thread is None
