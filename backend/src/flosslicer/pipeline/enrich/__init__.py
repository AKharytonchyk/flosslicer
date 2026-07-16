"""Optional ML enrich stage (Constitution Principles III & IV).

Runs models to produce cached artifacts (subject matte, semantic labels, depth) that
later stages consume. Every model output is frozen to disk and hashed, so the
deterministic planner never re-runs a model. Skipped entirely when ML is off; every
assist has a classical or manual fallback.
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from ...models.config import EnrichConfig, MatteMode
from ...models.enrich import EnrichArtifacts
from . import registry
from .device import torch_available


@dataclass
class LoadedEnrich:
    matte: np.ndarray | None = None  # (H, W) bool foreground
    labels: np.ndarray | None = None  # (H, W) int ADE20k labels
    id2label: dict[int, str] | None = None
    depth: np.ndarray | None = None  # (H, W) float 0..1

    @property
    def is_empty(self) -> bool:
        return self.matte is None and self.labels is None and self.depth is None


def _enrich_dir(source_ref: str, cfg: EnrichConfig) -> Path:
    base = Path(os.environ.get("FLOSSLICER_CACHE", Path.home() / ".flosslicer")) / "enrich"
    key = hashlib.blake2b(
        json.dumps(
            {"src": source_ref, "cfg": cfg.model_dump(mode="json")}, sort_keys=True
        ).encode(),
        digest_size=12,
    ).hexdigest()
    return base / key


def run_enrich(rgb: np.ndarray, source_ref: str, cfg: EnrichConfig) -> EnrichArtifacts:
    """Run the requested assists, freezing each output to disk. Empty if ML is off."""
    if not cfg.any_enabled:
        return EnrichArtifacts()

    out = _enrich_dir(source_ref, cfg)
    out.mkdir(parents=True, exist_ok=True)
    matte_ref = labels_ref = depth_ref = None
    model_ids: dict[str, str] = {}
    variant = cfg.model_variant.value

    # Matte: auto (model, with classical fallback) or manual (a provided mask).
    if cfg.matte is MatteMode.auto and torch_available():
        from . import matte as matte_mod

        mask = matte_mod.run(rgb, variant)
        p = out / "matte.npy"
        np.save(p, mask)
        matte_ref = str(p)
        model_ids["matte"] = registry.model_id("matte", variant)
    elif cfg.matte is MatteMode.manual and cfg.manual_mask_ref:
        matte_ref = cfg.manual_mask_ref

    if cfg.semantic and torch_available():
        from . import semantic as semantic_mod

        labels, id2label = semantic_mod.run(rgb, variant)
        p = out / "labels.npy"
        np.save(p, labels)
        (out / "labels.json").write_text(json.dumps(id2label))
        labels_ref = str(p)
        model_ids["semantic"] = registry.model_id("semantic", variant)

    if cfg.depth and torch_available():
        from . import depth as depth_mod

        d = depth_mod.run(rgb, variant)
        p = out / "depth.npy"
        np.save(p, d)
        depth_ref = str(p)
        model_ids["depth"] = registry.model_id("depth", variant)

    return EnrichArtifacts(
        matte_ref=matte_ref,
        labels_ref=labels_ref,
        depth_ref=depth_ref,
        model_ids=model_ids,
    )


def load_artifacts(artifacts: EnrichArtifacts) -> LoadedEnrich:
    """Read frozen artifacts back into arrays for the deterministic stages."""
    loaded = LoadedEnrich()
    if artifacts.matte_ref:
        p = Path(artifacts.matte_ref)
        if p.suffix == ".npy":
            loaded.matte = np.load(p).astype(bool)
        else:  # a manual mask image
            from ...image_io import load_rgb

            rgb, _ = load_rgb(p)
            loaded.matte = rgb.mean(axis=2) > 127
    if artifacts.labels_ref:
        loaded.labels = np.load(artifacts.labels_ref).astype(np.int64)
        names = Path(artifacts.labels_ref).with_name("labels.json")
        if names.exists():
            loaded.id2label = {int(k): v for k, v in json.loads(names.read_text()).items()}
    if artifacts.depth_ref:
        loaded.depth = np.load(artifacts.depth_ref).astype(np.float32)
    return loaded
