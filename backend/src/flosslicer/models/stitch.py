"""Fill-style and stitch contracts (frozen).

Kept free of geometry imports so `geometry.py` can import from here without a cycle.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

Point = tuple[float, float]


class FillStyleKind(StrEnum):
    satin = "satin"
    long_and_short = "long_and_short"
    open_mesh = "open_mesh"
    seed_scatter = "seed_scatter"
    french_knots = "french_knots"
    stroke_only = "stroke_only"


class RenderMode(StrEnum):
    fill = "fill"
    stroke = "stroke"
    fill_and_stroke = "fill_and_stroke"


class StitchKind(StrEnum):
    run = "run"
    satin = "satin"
    knot = "knot"
    seed = "seed"


class FillStyle(BaseModel):
    model_config = ConfigDict(frozen=True)

    kind: FillStyleKind
    params: dict[str, float] = Field(default_factory=dict)


class Stitch(BaseModel):
    """A single stitch in mm coordinates. Length/density are validated in stage 6."""

    model_config = ConfigDict(frozen=True)

    kind: StitchKind
    points: tuple[Point, ...]
    thread_code: str
