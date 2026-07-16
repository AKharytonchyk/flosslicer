"""Semantic labels (SegFormer, ADE20k) — seeds better default fill styles."""

from __future__ import annotations

import numpy as np

from . import registry
from .device import torch_device


def run(rgb: np.ndarray, variant: str = "small") -> tuple[np.ndarray, dict[int, str]]:
    """Return a per-pixel ADE20k label map + the id→label names."""
    import torch
    import torch.nn.functional as F
    from PIL import Image
    from transformers import AutoImageProcessor, AutoModelForSemanticSegmentation

    mid = registry.model_id("semantic", variant)
    device = torch_device()
    proc = AutoImageProcessor.from_pretrained(mid)
    model = AutoModelForSemanticSegmentation.from_pretrained(mid).to(device).eval()

    inputs = proc(images=Image.fromarray(rgb), return_tensors="pt").to(device)
    with torch.no_grad():
        logits = model(**inputs).logits  # (1, C, h, w)
    up = F.interpolate(logits, size=rgb.shape[:2], mode="bilinear", align_corners=False)
    labels = up.argmax(dim=1)[0].cpu().numpy().astype(np.int32)
    id2label = {int(k): str(v) for k, v in model.config.id2label.items()}
    return labels, id2label
