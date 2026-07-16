"""Thread catalog loader.

Catalogs are JSON data files holding `code`, `name`, and `srgb`. Lab is computed at
load time (sRGB -> CIELAB, D65) so the JSON stays small and there is one source of
truth for the conversion. Nearest-thread search here is a fast Euclidean-Lab
baseline; the palette stage refines matches with exact CIEDE2000 (US1 / T028).
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import numpy as np

from ..models.color import ThreadColor, ThreadPalette

_PALETTES_DIR = Path(__file__).resolve().parent


def _srgb_to_linear(c: np.ndarray) -> np.ndarray:
    c = c / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def srgb_to_lab(rgb: tuple[int, int, int]) -> tuple[float, float, float]:
    """Convert an 8-bit sRGB triple to CIELAB (D65)."""
    lin = _srgb_to_linear(np.asarray(rgb, dtype=np.float64))
    # linear sRGB -> XYZ (D65)
    m = np.array(
        [
            [0.4124564, 0.3575761, 0.1804375],
            [0.2126729, 0.7151522, 0.0721750],
            [0.0193339, 0.1191920, 0.9503041],
        ]
    )
    xyz = m @ lin
    white = np.array([0.95047, 1.0, 1.08883])
    xyz = xyz / white
    eps = 216.0 / 24389.0
    kappa = 24389.0 / 27.0
    f = np.where(xyz > eps, np.cbrt(xyz), (kappa * xyz + 16.0) / 116.0)
    L = 116.0 * f[1] - 16.0
    a = 500.0 * (f[0] - f[1])
    b = 200.0 * (f[1] - f[2])
    return (float(L), float(a), float(b))


def available_catalogs() -> list[str]:
    return sorted(p.stem for p in _PALETTES_DIR.glob("*.json"))


@lru_cache(maxsize=8)
def load_catalog(name: str = "dmc") -> ThreadPalette:
    path = _PALETTES_DIR / f"{name}.json"
    if not path.exists():
        raise FileNotFoundError(f"unknown catalog {name!r} (looked in {path})")
    raw = json.loads(path.read_text(encoding="utf-8"))
    entries = raw["threads"] if isinstance(raw, dict) else raw
    threads = tuple(
        ThreadColor(
            code=str(e["code"]),
            name=str(e["name"]),
            srgb=(int(e["srgb"][0]), int(e["srgb"][1]), int(e["srgb"][2])),
            lab=srgb_to_lab((int(e["srgb"][0]), int(e["srgb"][1]), int(e["srgb"][2]))),
        )
        for e in entries
    )
    return ThreadPalette(catalog=name, threads=threads)


def lab_matrix(palette: ThreadPalette) -> np.ndarray:
    """(N, 3) array of catalog Lab values, for vectorized nearest search."""
    return np.array([t.lab for t in palette.threads], dtype=np.float64)


def nearest_euclidean(palette: ThreadPalette, lab: tuple[float, float, float]) -> int:
    """Index of the nearest thread by Euclidean Lab distance (a fast prefilter)."""
    mat = lab_matrix(palette)
    d = np.linalg.norm(mat - np.asarray(lab, dtype=np.float64), axis=1)
    return int(np.argmin(d))
