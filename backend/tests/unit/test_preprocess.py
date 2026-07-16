"""Preprocess stage (T026)."""

from __future__ import annotations

import numpy as np

from flosslicer.calibration import derive
from flosslicer.models import RunConfig, SizeMode, SizeSpec, ThreadSpec
from flosslicer.pipeline.preprocess import preprocess


def _stripes(h: int = 60, w: int = 60) -> np.ndarray:
    img = np.zeros((h, w, 3), dtype=np.uint8)
    img[:, : w // 3] = (200, 20, 50)
    img[:, w // 3 : 2 * w // 3] = (20, 140, 40)
    img[:, 2 * w // 3 :] = (20, 60, 140)
    return img


def _cfg(**kw) -> RunConfig:
    base = dict(
        size=SizeSpec(mode=SizeMode.wh, width_mm=30, height_mm=30),
        thread=ThreadSpec(strands=3),
        target_colors=3,
        seed=7,
    )
    base.update(kw)
    return RunConfig(**base)


def test_preprocess_grid_matches_calibration():
    cfg = _cfg()
    dp = derive(cfg.size, cfg.thread, cfg.oversample_k)
    out = preprocess(_stripes(), cfg)
    assert out.lab.shape == (dp.grid_h, dp.grid_w, 3)
    assert out.rgb.shape == (dp.grid_h, dp.grid_w, 3)
    assert out.params.grid_w == dp.grid_w and out.params.grid_h == dp.grid_h


def test_preprocess_lab_range_is_sane():
    out = preprocess(_stripes(), _cfg())
    assert out.lab[..., 0].min() >= 0.0
    assert out.lab[..., 0].max() <= 100.0 + 1e-6


def test_preprocess_rejects_non_rgb():
    import pytest

    with pytest.raises(ValueError):
        preprocess(np.zeros((10, 10), dtype=np.uint8), _cfg())
