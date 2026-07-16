"""Image loading + saving helpers (adapters use these; stages take arrays)."""

from __future__ import annotations

import hashlib
import os
from pathlib import Path

import numpy as np
from PIL import Image

from .models.image import SourceImage

_SUPPORTED = {"JPEG": "jpeg", "PNG": "png", "WEBP": "webp", "BMP": "bmp", "TIFF": "tiff"}


class UnsupportedImage(ValueError):
    """Raised when an image cannot be decoded or is an unsupported format."""


def image_cache_dir() -> Path:
    """Where uploaded images are cached (honors FLOSSLICER_CACHE; read at call time)."""
    base = Path(os.environ.get("FLOSSLICER_CACHE", Path.home() / ".flosslicer"))
    return base / "images"


def cache_image(data: bytes, filename: str = "upload.png") -> Path:
    """Persist uploaded image bytes at a stable content-addressed path.

    A saved project can then reload its source across sessions (browser uploads have
    no stable path of their own).
    """
    digest = hashlib.blake2b(data, digest_size=16).hexdigest()
    ext = Path(filename).suffix or ".png"
    cache_dir = image_cache_dir()
    cache_dir.mkdir(parents=True, exist_ok=True)
    p = cache_dir / f"{digest}{ext}"
    if not p.exists():
        p.write_bytes(data)
    return p


def load_rgb(path: str | Path) -> tuple[np.ndarray, SourceImage]:
    """Load an image as an (H, W, 3) uint8 RGB array + its SourceImage metadata."""
    p = Path(path)
    if not p.exists():
        raise UnsupportedImage(f"no such image: {p}")
    try:
        img = Image.open(p)
        fmt = img.format or ""
        img = img.convert("RGB")
    except Exception as exc:  # noqa: BLE001
        raise UnsupportedImage(f"cannot decode image {p}: {exc}") from exc

    rgb = np.asarray(img, dtype=np.uint8)
    digest = hashlib.blake2b(p.read_bytes(), digest_size=16).hexdigest()
    source = SourceImage(
        ref=f"{p}#{digest}",
        orig_w_px=rgb.shape[1],
        orig_h_px=rgb.shape[0],
        format=_SUPPORTED.get(fmt, fmt.lower() or "unknown"),
    )
    return rgb, source


def save_png(rgb: np.ndarray, path: str | Path) -> Path:
    """Save an (H, W, 3) uint8 RGB array as a PNG."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.ascontiguousarray(rgb.astype(np.uint8))).save(p, format="PNG")
    return p
