"""In-memory project store (single local user, no database)."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any

import numpy as np

from ..models.image import SourceImage


@dataclass
class Project:
    id: str
    rgb: np.ndarray
    source: SourceImage
    config: Any = None  # last RunConfig used (carries overrides)
    pre: Any = None  # cached PreprocessOutput (with the working-grid Lab image)
    hierarchy: Any = None  # cached Hierarchy (reused across N / override changes)
    hierarchy_key: str | None = None
    enrich_loaded: Any = None  # cached LoadedEnrich (frozen matte/labels/depth)
    enrich_key: str | None = None
    last: Any = None  # last PaletteOutput (kept loosely typed to avoid heavy import)
    plan: Any = None  # last StitchPlan (full slice)


class ProjectStore:
    def __init__(self) -> None:
        self._projects: dict[str, Project] = {}

    def create(self, rgb: np.ndarray, source: SourceImage) -> Project:
        pid = uuid.uuid4().hex
        self._projects[pid] = Project(id=pid, rgb=rgb, source=source)
        return self._projects[pid]

    def get(self, pid: str) -> Project | None:
        return self._projects.get(pid)


store = ProjectStore()
