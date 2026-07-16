"""Configuration contracts (frozen).

`RunConfig` is the one object that drives a run. All physical quantities are in
millimeters. The single integer `seed` drives all randomness in the pipeline.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, model_validator


class SizeMode(StrEnum):
    wh = "wh"
    hoop = "hoop"


class DirectionMode(StrEnum):
    simple = "simple"
    flow = "flow"


class SliceMode(StrEnum):
    draft = "draft"
    full = "full"


class MatteMode(StrEnum):
    off = "off"
    auto = "auto"
    manual = "manual"


class ModelVariant(StrEnum):
    full = "full"
    small = "small"


class SizeSpec(BaseModel):
    """Finished size in mm, either width x height or a hoop diameter."""

    model_config = ConfigDict(frozen=True)

    mode: SizeMode = SizeMode.wh
    width_mm: float | None = Field(default=None, gt=0)
    height_mm: float | None = Field(default=None, gt=0)
    hoop_diameter_mm: float | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def _check_mode_fields(self) -> SizeSpec:
        if self.mode is SizeMode.wh:
            if self.width_mm is None or self.height_mm is None:
                raise ValueError("wh mode requires width_mm and height_mm")
        elif self.hoop_diameter_mm is None:
            raise ValueError("hoop mode requires hoop_diameter_mm")
        return self

    @property
    def extent_mm(self) -> tuple[float, float]:
        """Bounding (width, height) in mm; a hoop is treated as a square fit."""
        if self.mode is SizeMode.wh:
            assert self.width_mm is not None and self.height_mm is not None
            return (self.width_mm, self.height_mm)
        assert self.hoop_diameter_mm is not None
        return (self.hoop_diameter_mm, self.hoop_diameter_mm)


class ThreadSpec(BaseModel):
    """The thread: catalog + strand count (which sets how fine the pattern can be)."""

    model_config = ConfigDict(frozen=True)

    catalog: str = "dmc"
    strands: int = Field(ge=1, le=6)


class EnrichConfig(BaseModel):
    """Optional ML assists. Defaults are all off (the classical baseline)."""

    model_config = ConfigDict(frozen=True)

    matte: MatteMode = MatteMode.off
    manual_mask_ref: str | None = None
    semantic: bool = False
    depth: bool = False
    model_variant: ModelVariant = ModelVariant.full

    @property
    def any_enabled(self) -> bool:
        return self.matte is not MatteMode.off or self.semantic or self.depth


class ClusterOverride(BaseModel):
    model_config = ConfigDict(frozen=True)

    thread_code: str | None = None
    leave_as_fabric: bool = False


class RegionOverride(BaseModel):
    model_config = ConfigDict(frozen=True)

    fill_style: str | None = None
    render_mode: str | None = None
    direction_handle_deg: float | None = None


class Overrides(BaseModel):
    """Declarative per-cluster and per-region overrides (never hand-edited stitches)."""

    model_config = ConfigDict(frozen=True)

    clusters: dict[int, ClusterOverride] = Field(default_factory=dict)
    regions: dict[int, RegionOverride] = Field(default_factory=dict)


class RunConfig(BaseModel):
    """The full configuration for one slice."""

    model_config = ConfigDict(frozen=True)

    size: SizeSpec
    thread: ThreadSpec
    target_colors: int = Field(ge=2, le=64)
    oversample_k: float = Field(default=2.5, ge=1.0, le=4.0)
    direction_mode: DirectionMode = DirectionMode.simple
    # Auto-detect a flat surround (the cluster dominating the image border) and leave
    # it as fabric by default — embroidery's background is the fabric itself. The maker
    # can override any cluster back to stitched.
    auto_background: bool = True
    enrich: EnrichConfig = Field(default_factory=EnrichConfig)
    overrides: Overrides = Field(default_factory=Overrides)
    seed: int = 0
    mode: SliceMode = SliceMode.draft


class DerivedParams(BaseModel):
    """Working parameters derived from thread width in preprocess (all estimates)."""

    model_config = ConfigDict(frozen=True)

    w_mm: float = Field(gt=0)
    px_per_mm: float = Field(gt=0)
    grid_w: int = Field(gt=0)
    grid_h: int = Field(gt=0)
    density_per_mm: float = Field(gt=0)
    min_region_area_mm2: float = Field(gt=0)
    blur_scale_mm: float = Field(gt=0)
    is_estimate: bool = True
