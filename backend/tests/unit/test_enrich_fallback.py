"""Enrich plumbing: fallbacks, gating, freeze/load roundtrip (T094).

These stay model-free (no weight downloads); real inference is exercised separately.
"""

from __future__ import annotations

import numpy as np

from flosslicer.image_io import load_rgb
from flosslicer.models.config import EnrichConfig, MatteMode
from flosslicer.models.enrich import EnrichArtifacts
from flosslicer.pipeline.enrich import load_artifacts, run_enrich
from flosslicer.pipeline.enrich.device import select_device
from flosslicer.pipeline.enrich.fallback import full_frame_matte, grabcut_matte
from flosslicer.pipeline.enrich.registry import model_id, style_hint_for_label


def test_all_off_produces_empty_artifacts():
    rgb, source = load_rgb("tests/fixtures/flower.png")
    art = run_enrich(rgb, source.ref, EnrichConfig())  # all off
    assert art.is_empty


def test_grabcut_matte_is_a_boolean_mask():
    rgb, _ = load_rgb("tests/fixtures/flower.png")
    mask = grabcut_matte(rgb)
    assert mask.dtype == bool
    assert mask.shape == rgb.shape[:2]
    assert full_frame_matte(rgb).all()


def test_manual_matte_ref_passes_through(tmp_path, monkeypatch):
    monkeypatch.setenv("FLOSSLICER_CACHE", str(tmp_path))
    rgb, source = load_rgb("tests/fixtures/flower.png")
    cfg = EnrichConfig(matte=MatteMode.manual, manual_mask_ref="tests/fixtures/flower.png")
    art = run_enrich(rgb, source.ref, cfg)
    assert art.matte_ref == "tests/fixtures/flower.png"
    loaded = load_artifacts(art)
    assert loaded.matte is not None and loaded.matte.shape == rgb.shape[:2]


def test_load_artifacts_roundtrip(tmp_path):
    matte = np.zeros((10, 12), dtype=bool)
    matte[2:8, 2:8] = True
    labels = np.zeros((10, 12), dtype=np.int64)
    depth = np.linspace(0, 1, 120, dtype=np.float32).reshape(10, 12)
    np.save(tmp_path / "matte.npy", matte)
    np.save(tmp_path / "labels.npy", labels)
    (tmp_path / "labels.json").write_text('{"0": "sky"}')
    np.save(tmp_path / "depth.npy", depth)
    loaded = load_artifacts(
        EnrichArtifacts(
            matte_ref=str(tmp_path / "matte.npy"),
            labels_ref=str(tmp_path / "labels.npy"),
            depth_ref=str(tmp_path / "depth.npy"),
        )
    )
    assert np.array_equal(loaded.matte, matte)
    assert loaded.id2label == {0: "sky"}
    assert np.allclose(loaded.depth, depth)


def test_registry_and_device():
    assert model_id("depth", "small").startswith("depth-anything/")
    assert style_hint_for_label("sky") == "long_and_short"
    assert style_hint_for_label("sand") == "seed_scatter"
    assert select_device() in {"cuda", "hip", "mps", "cpu"}
