"""Compose the stitch stages (segment → vectorize → direction → stitch → order)
into a StitchPlan from a preprocessed image + palette result.

This is the classical, CPU-only path that turns a color plan into a hand-stitchable
pattern. Deterministic given (image, RunConfig, seed, frozen enrich artifacts). ML
enrich outputs (matte/labels/depth) are inputs here — never a replacement for the
deterministic planner (Principle IV).
"""

from __future__ import annotations

import cv2
import numpy as np

from ..cache import hash_obj
from ..models.config import DirectionMode, RunConfig
from ..models.geometry import StitchPlan
from ..models.stitch import FillStyle, FillStyleKind, RenderMode
from ..rng import SeededRNG
from .direction import direction_flow, direction_simple, pca_shape
from .enrich import LoadedEnrich, registry
from .order import order
from .palette import PaletteOutput
from .preprocess import PreprocessOutput
from .segment import segment
from .stitch import choose_style, stitch_region
from .vectorize import vectorize


def _to_grid(arr: np.ndarray, grid_w: int, grid_h: int, nearest: bool) -> np.ndarray:
    interp = cv2.INTER_NEAREST if nearest else cv2.INTER_LINEAR
    return cv2.resize(arr, (grid_w, grid_h), interpolation=interp)


def build_plan(
    pre: PreprocessOutput,
    palette_out: PaletteOutput,
    cfg: RunConfig,
    loaded: LoadedEnrich | None = None,
) -> StitchPlan:
    params = pre.params
    result = palette_out.result
    loaded = loaded or LoadedEnrich()

    fabric_ids = frozenset(
        c.id for c in result.clusters if c.leave_as_fabric or c.effective_thread is None
    )
    code_of: dict[int, str | None] = {
        c.id: (c.effective_thread.code if c.effective_thread else None) for c in result.clusters
    }

    seg = segment(palette_out.indexed, params, fabric_ids, palette_out.background_mask)
    regions = vectorize(seg, params)

    # Enrich artifacts, resized to the working grid (ML proposes, math disposes).
    labels_grid = (
        _to_grid(loaded.labels, params.grid_w, params.grid_h, nearest=True)
        if loaded.labels is not None
        else None
    )
    depth_grid = (
        _to_grid(loaded.depth, params.grid_w, params.grid_h, nearest=False)
        if loaded.depth is not None
        else None
    )

    rng = SeededRNG(cfg.seed)
    built: list = []
    region_stitches: dict[int, list] = {}
    region_overrides = cfg.overrides.regions

    for region in regions:
        mask = seg.labels_img == region.id
        shape = pca_shape(mask)
        ov = region_overrides.get(region.id)

        # Semantic label (majority ADE20k class over the region), if enrich ran.
        label_name = region.semantic_label
        if labels_grid is not None and loaded.id2label is not None:
            vals = labels_grid[mask]
            if vals.size:
                majority = int(np.bincount(vals).argmax())
                label_name = loaded.id2label.get(majority, label_name)

        handle = ov.direction_handle_deg if ov else None
        flow_field = None
        if cfg.direction_mode is DirectionMode.flow:
            direction, flow_field = direction_flow(mask, shape, handle, depth_grid)
        else:
            direction = direction_simple(shape, handle)

        if ov and ov.fill_style:
            style = FillStyle(kind=FillStyleKind(ov.fill_style))
        elif region.fill_style:
            style = region.fill_style
        else:
            hint = registry.style_hint_for_label(label_name)
            style = (
                FillStyle(kind=FillStyleKind(hint))
                if hint
                else choose_style(shape, params, label_name)
            )
        render_mode = RenderMode(ov.render_mode) if ov and ov.render_mode else region.render_mode

        region_for_stitch = region.model_copy(update={"render_mode": render_mode})
        code = code_of.get(region.cluster_id) or "unknown"
        stitches = stitch_region(
            region_for_stitch,
            shape,
            params,
            rng.for_stage(f"stitch-{region.id}"),
            code,
            style=style,
            flow_field=flow_field,
        )
        built_region = region.model_copy(
            update={
                "fill_style": style,
                "render_mode": render_mode,
                "direction": direction,
                "stitch_count": len(stitches),
                "semantic_label": label_name,
            }
        )
        built.append(built_region)
        region_stitches[region.id] = stitches

    config_hash = hash_obj({"config": cfg.model_dump(), "source": result.indexed_ref})
    return order(built, region_stitches, code_of, cfg.seed, config_hash)
