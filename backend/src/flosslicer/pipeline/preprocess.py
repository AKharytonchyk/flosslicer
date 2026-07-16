"""Stage 1 — preprocess.

Thread-width calibration + resize to the working grid, edge-preserving denoise at
blur scale ∝ w (so the segmenter never chases sub-stitch specks), optional matte,
then convert to CIELAB. Pure and deterministic.
"""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np
from skimage.color import rgb2lab

from ..calibration import derive
from ..models.config import DerivedParams, RunConfig
from ..runner import register_stage


@dataclass
class PreprocessOutput:
    params: DerivedParams
    lab: np.ndarray  # (grid_h, grid_w, 3) float64 CIELAB
    rgb: np.ndarray  # (grid_h, grid_w, 3) uint8 working-resolution RGB
    mask: np.ndarray | None  # (grid_h, grid_w) bool foreground, or None (full frame)


@register_stage("preprocess")
def preprocess(
    rgb: np.ndarray, cfg: RunConfig, matte: np.ndarray | None = None
) -> PreprocessOutput:
    """Resize + denoise + Lab. `rgb` is an (H, W, 3) uint8 array."""
    if rgb.ndim != 3 or rgb.shape[2] != 3:
        raise ValueError("preprocess expects an (H, W, 3) RGB array")

    params = derive(cfg.size, cfg.thread, cfg.oversample_k)

    # Resize to the working grid derived from thread width (INTER_AREA for downscale).
    interp = cv2.INTER_AREA
    if params.grid_w > rgb.shape[1] or params.grid_h > rgb.shape[0]:
        interp = cv2.INTER_CUBIC
    resized = cv2.resize(rgb, (params.grid_w, params.grid_h), interpolation=interp)

    # Edge-preserving denoise; spatial sigma ≈ blur scale in pixels.
    sigma_space = max(1.0, params.blur_scale_mm * params.px_per_mm)
    d = int(max(3, round(2 * sigma_space)))
    denoised = cv2.bilateralFilter(resized, d=d, sigmaColor=25.0, sigmaSpace=sigma_space)

    mask: np.ndarray | None = None
    if matte is not None:
        mask = cv2.resize(
            matte.astype(np.uint8), (params.grid_w, params.grid_h), interpolation=cv2.INTER_NEAREST
        ).astype(bool)

    lab = rgb2lab(denoised.astype(np.float64) / 255.0)
    return PreprocessOutput(params=params, lab=lab, rgb=denoised, mask=mask)
