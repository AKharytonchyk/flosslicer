"""Enrich (stage 0) artifacts contract (frozen).

Every field is a reference to an artifact frozen to disk and hashed into the cache,
so the deterministic planner never depends on re-running a model.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class EnrichArtifacts(BaseModel):
    model_config = ConfigDict(frozen=True)

    matte_ref: str | None = None  # foreground/background mask
    labels_ref: str | None = None  # per-pixel semantic labels
    depth_ref: str | None = None  # depth map
    model_ids: dict[str, str] = Field(default_factory=dict)  # provenance
    is_estimate: bool = True

    @property
    def is_empty(self) -> bool:
        return not (self.matte_ref or self.labels_ref or self.depth_ref)
