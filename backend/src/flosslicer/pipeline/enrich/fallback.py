"""Classical / manual fallbacks for each assist (no GPU, no model).

These are what make the assists fully optional: with ML off (or unavailable), the
tool still works — manual/full-frame matte, no semantic labels (geometry defaults),
and 2D flow (no depth).
"""

from __future__ import annotations

import numpy as np


def full_frame_matte(rgb: np.ndarray) -> np.ndarray:
    """No cutout: the whole frame is foreground."""
    return np.ones(rgb.shape[:2], dtype=bool)


def grabcut_matte(rgb: np.ndarray, margin: float = 0.08) -> np.ndarray:
    """Classical auto-cutout via OpenCV GrabCut, initialized from a center rectangle.

    A deterministic, model-free subject matte for when ML is off.
    """
    import cv2

    h, w = rgb.shape[:2]
    mask = np.zeros((h, w), np.uint8)
    mx, my = int(w * margin), int(h * margin)
    rect = (mx, my, max(1, w - 2 * mx), max(1, h - 2 * my))
    bgd = np.zeros((1, 65), np.float64)
    fgd = np.zeros((1, 65), np.float64)
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    try:
        cv2.grabCut(bgr, mask, rect, bgd, fgd, 5, cv2.GC_INIT_WITH_RECT)
    except Exception:
        return full_frame_matte(rgb)
    return np.isin(mask, (cv2.GC_FGD, cv2.GC_PR_FGD))
