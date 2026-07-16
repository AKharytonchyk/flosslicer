"""Host capability detection (T017)."""

from __future__ import annotations

from flosslicer.capabilities import detect


def test_ml_off_env_forces_cpu_baseline(monkeypatch):
    monkeypatch.setenv("FLOSSLICER_NO_ML", "1")
    caps = detect()
    assert caps.ml_available is False
    assert caps.device == "cpu"
    assert caps.features.matte is False
    assert caps.model_variant == "small"


def test_detect_returns_known_tier(monkeypatch):
    monkeypatch.setenv("FLOSSLICER_NO_ML", "1")
    caps = detect()
    assert caps.tier in {"mac_arm", "linux_rocm", "linux", "cpu"}
