"""Region, direction, and the final StitchPlan contracts (frozen).

Imports only from `stitch.py` and `config.py` (no cycle).
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from .config import DirectionMode
from .stitch import FillStyle, RenderMode, Stitch

Point = tuple[float, float]
Ring = tuple[Point, ...]


class DirectionField(BaseModel):
    """Per-region stitch orientation: a single angle or a flowing field."""

    model_config = ConfigDict(frozen=True)

    mode: DirectionMode
    angle_deg: float | None = None  # when mode == simple
    field_ref: str | None = None  # artifact ref to a double-angle field (flow)
    handle_deg: float | None = None  # maker's declarative nudge


class Region(BaseModel):
    """A contiguous stitchable area — the unit of per-region control."""

    model_config = ConfigDict(frozen=True)

    id: int
    cluster_id: int
    outer: Ring
    holes: tuple[Ring, ...] = ()
    veins: tuple[Ring, ...] = ()
    area_mm2: float = Field(ge=0)
    semantic_label: str | None = None
    fill_style: FillStyle | None = None
    render_mode: RenderMode = RenderMode.fill
    direction: DirectionField | None = None
    stitch_count: int = Field(default=0, ge=0)


class StitchPlan(BaseModel):
    """The complete, ordered plan — the preview + export source."""

    model_config = ConfigDict(frozen=True)

    regions: tuple[Region, ...]
    order: tuple[int, ...] = ()  # region ids grouped by thread color
    stitches: tuple[Stitch, ...] = ()
    color_changes: int = Field(default=0, ge=0)
    totals: dict[str, int] = Field(default_factory=dict)  # thread_code -> stitch count
    config_hash: str | None = None
    seed: int = 0
