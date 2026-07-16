"""Host-tier + device detection (Constitution Principle III).

Chosen at startup. The deterministic classical core runs on every tier with no GPU
and no model; only the optional enrich stage cares about the device. Device
selection order: hip/cuda -> mps -> openvino(cpu/igpu) -> cpu.
"""

from __future__ import annotations

import platform

from pydantic import BaseModel

from .determinism import ml_disabled


class Features(BaseModel):
    matte: bool = False
    semantic: bool = False
    depth: bool = False


class Capabilities(BaseModel):
    tier: str  # "mac_arm" | "linux_rocm" | "linux" | "cpu"
    device: str  # "cuda" | "hip" | "mps" | "openvino" | "cpu"
    ml_available: bool
    model_variant: str  # "full" | "small"
    features: Features


def _detect_torch_device() -> str | None:
    """Return a torch device string if torch is installed and a backend is usable."""
    try:
        import torch  # type: ignore
    except Exception:
        return None
    try:
        if torch.cuda.is_available():
            # ROCm builds also report through the cuda API; distinguish via version.
            return "hip" if getattr(torch.version, "hip", None) else "cuda"
        if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
            return "mps"
    except Exception:
        return None
    return None


def _openvino_available() -> bool:
    try:
        import openvino  # type: ignore  # noqa: F401

        return True
    except Exception:
        return False


def detect() -> Capabilities:
    system = platform.system()
    machine = platform.machine().lower()

    device = "cpu"
    ml_available = False

    if not ml_disabled():
        torch_device = _detect_torch_device()
        if torch_device is not None:
            device = torch_device
            ml_available = True
        elif _openvino_available():
            device = "openvino"
            ml_available = True

    if system == "Darwin" and machine in ("arm64", "aarch64"):
        tier = "mac_arm"
    elif system == "Linux" and device == "hip":
        tier = "linux_rocm"
    elif system == "Linux":
        tier = "linux"
    else:
        tier = "cpu"

    # Full-size models on GPU tiers; small variants elsewhere.
    model_variant = "full" if device in ("cuda", "hip", "mps") else "small"

    features = Features(matte=ml_available, semantic=ml_available, depth=ml_available)
    return Capabilities(
        tier=tier,
        device=device,
        ml_available=ml_available,
        model_variant=model_variant,
        features=features,
    )
