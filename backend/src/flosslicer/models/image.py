"""Source image contract (frozen)."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class SourceImage(BaseModel):
    """The uploaded photograph or drawing being converted."""

    model_config = ConfigDict(frozen=True)

    ref: str  # content-addressed path/hash of the raster
    orig_w_px: int = Field(gt=0)
    orig_h_px: int = Field(gt=0)
    format: str  # e.g. "jpeg", "png"
