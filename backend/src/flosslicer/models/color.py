"""Color & palette contracts (frozen)."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

Lab = tuple[float, float, float]
Rgb = tuple[int, int, int]


class ThreadColor(BaseModel):
    """One real, named catalog thread (DMC by default)."""

    model_config = ConfigDict(frozen=True)

    code: str
    name: str
    srgb: Rgb
    lab: Lab


class ThreadPalette(BaseModel):
    """A loaded thread catalog."""

    model_config = ConfigDict(frozen=True)

    catalog: str
    threads: tuple[ThreadColor, ...]


class HierarchyLeaf(BaseModel):
    model_config = ConfigDict(frozen=True)

    lab: Lab
    weight: float = Field(ge=0)  # pixel fraction


class HierarchyMerge(BaseModel):
    model_config = ConfigDict(frozen=True)

    child_a: int
    child_b: int
    parent: int
    distance: float = Field(ge=0)


class ColorHierarchy(BaseModel):
    """Dendrogram from agglomerative Lab merging; cutting at N is monotone."""

    model_config = ConfigDict(frozen=True)

    leaves: tuple[HierarchyLeaf, ...]
    merges: tuple[HierarchyMerge, ...]


class PaletteCluster(BaseModel):
    """One reduced color + its mapped thread and stats."""

    model_config = ConfigDict(frozen=True)

    id: int
    lab_centroid: Lab
    coverage: float = Field(ge=0, le=1)
    thread: ThreadColor | None = None
    thread_override: ThreadColor | None = None
    match_delta_e: float | None = None  # CIEDE2000 to chosen thread (estimate)
    leave_as_fabric: bool = False

    @property
    def effective_thread(self) -> ThreadColor | None:
        if self.leave_as_fabric:
            return None
        return self.thread_override or self.thread


class PaletteResult(BaseModel):
    """Palette-stage output; feeds all three preview layers."""

    model_config = ConfigDict(frozen=True)

    clusters: tuple[PaletteCluster, ...]
    requested_n: int
    distinct_count: int  # TRUE distinct threads after snapping/collisions
    collisions: tuple[tuple[int, ...], ...] = ()
    indexed_ref: str | None = None
    hierarchy: ColorHierarchy | None = None
