"""Device selection for the ML enrich stage.

Order: hip/cuda → mps → openvino(cpu/igpu) → cpu. safetensors weights are
backend-agnostic; only the runtime differs. Torch is an optional extra — importing
this module never requires it.
"""

from __future__ import annotations


def torch_available() -> bool:
    try:
        import torch  # noqa: F401

        return True
    except Exception:
        return False


def select_device() -> str:
    """Best available torch device string, or 'cpu'."""
    try:
        import torch
    except Exception:
        return "cpu"
    try:
        if torch.cuda.is_available():
            return "hip" if getattr(torch.version, "hip", None) else "cuda"
        if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
            return "mps"
    except Exception:
        return "cpu"
    return "cpu"


def torch_device():
    """A torch.device for inference (maps our 'hip' back to the cuda API)."""
    import torch

    name = select_device()
    return torch.device("cuda" if name == "hip" else name)
