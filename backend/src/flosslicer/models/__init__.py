"""Frozen contracts — the single source of truth for every stage and adapter.

Freeze these before implementing stages (Constitution Principle I).
"""

from __future__ import annotations

from .color import (
    ColorHierarchy,
    HierarchyLeaf,
    HierarchyMerge,
    PaletteCluster,
    PaletteResult,
    ThreadColor,
    ThreadPalette,
)
from .config import (
    ClusterOverride,
    DerivedParams,
    DirectionMode,
    EnrichConfig,
    MatteMode,
    ModelVariant,
    Overrides,
    RegionOverride,
    RunConfig,
    SizeMode,
    SizeSpec,
    SliceMode,
    ThreadSpec,
)
from .enrich import EnrichArtifacts
from .export import ExportArtifact, ExportKind, ShoppingListItem
from .geometry import DirectionField, Region, StitchPlan
from .image import SourceImage
from .stitch import FillStyle, FillStyleKind, RenderMode, Stitch, StitchKind

__all__ = [
    "ClusterOverride",
    "ColorHierarchy",
    "DerivedParams",
    "DirectionField",
    "DirectionMode",
    "EnrichArtifacts",
    "EnrichConfig",
    "ExportArtifact",
    "ExportKind",
    "FillStyle",
    "FillStyleKind",
    "HierarchyLeaf",
    "HierarchyMerge",
    "MatteMode",
    "ModelVariant",
    "Overrides",
    "PaletteCluster",
    "PaletteResult",
    "Region",
    "RegionOverride",
    "RenderMode",
    "RunConfig",
    "ShoppingListItem",
    "SizeMode",
    "SizeSpec",
    "SliceMode",
    "SourceImage",
    "Stitch",
    "StitchKind",
    "StitchPlan",
    "ThreadColor",
    "ThreadPalette",
    "ThreadSpec",
]
