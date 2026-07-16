"""Form-following depth (Depth Anything V2) — feeds the flow-direction field.

Returns a normalized (0..1) depth map at the source resolution. Internally the model
may be non-deterministic across hardware, but the output is frozen as an artifact so
the stitch plan built from it stays reproducible (Principle IV).
"""

from __future__ import annotations

import numpy as np

from . import registry
from .device import torch_device


def run(rgb: np.ndarray, variant: str = "small") -> np.ndarray:
    import torch
    from PIL import Image
    from transformers import pipeline

    device = torch_device()
    pipe = pipeline("depth-estimation", model=registry.model_id("depth", variant), device=device)
    with torch.no_grad():
        out = pipe(Image.fromarray(rgb))
    depth = np.asarray(out["depth"], dtype=np.float32)
    depth = depth - float(depth.min())
    peak = float(depth.max())
    if peak > 0:
        depth = depth / peak
    return depth
