"""Output & deliverable contracts (frozen)."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from .color import ThreadColor


class ExportKind(StrEnum):
    chart_pdf = "chart_pdf"
    legend = "legend"
    plan_json = "plan_json"
    machine_pes = "machine_pes"
    machine_dst = "machine_dst"


class ExportArtifact(BaseModel):
    model_config = ConfigDict(frozen=True)

    kind: ExportKind
    ref: str | None = None
    available: bool = True  # machine kinds may be unavailable (reported, not fatal)
    reason: str | None = None


class ShoppingListItem(BaseModel):
    """One row of the legend / shopping list. Estimates are flagged."""

    model_config = ConfigDict(frozen=True)

    thread: ThreadColor
    coverage: float = Field(ge=0, le=1)
    match_quality: str  # label derived from match_delta_e (estimate)
    estimated_amount: float = Field(ge=0)
    amount_unit: str = "skeins"
    is_estimate: bool = True
