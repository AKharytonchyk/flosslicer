"""Subject matte (BiRefNet, Apache-2.0). Falls back to classical GrabCut.

BiRefNet's remote code may need extra deps (e.g. torchvision); on any failure we
degrade to the deterministic GrabCut matte so the assist is never a hard requirement.
"""

from __future__ import annotations

import numpy as np

from . import registry
from .device import torch_device
from .fallback import grabcut_matte


def run(rgb: np.ndarray, variant: str = "full") -> np.ndarray:
    """A boolean foreground mask at the source resolution."""
    try:
        return _birefnet(rgb, variant)
    except Exception:
        # Classical, model-free fallback (Principle III).
        return grabcut_matte(rgb)


def _birefnet(rgb: np.ndarray, variant: str) -> np.ndarray:
    import torch
    import torch.nn.functional as F
    from transformers import AutoModelForImageSegmentation

    mid = registry.model_id("matte", variant)
    device = torch_device()
    model = AutoModelForImageSegmentation.from_pretrained(mid, trust_remote_code=True)
    model = model.to(device).eval()

    size = 1024
    mean = torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1)
    std = torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1)
    x = torch.from_numpy(rgb).float().permute(2, 0, 1).unsqueeze(0) / 255.0
    x = F.interpolate(x, size=(size, size), mode="bilinear", align_corners=False)
    x = ((x - mean) / std).to(device)

    with torch.no_grad():
        out = model(x)
        logits = out[-1] if isinstance(out, (list, tuple)) else out.logits
        alpha = torch.sigmoid(logits)
    alpha = F.interpolate(alpha, size=rgb.shape[:2], mode="bilinear", align_corners=False)
    return (alpha[0, 0].cpu().numpy() > 0.5)
