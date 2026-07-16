"""Stage 3 — segment.

Connected components on the indexed image, then merge any region below the minimum
stitchable area into its best (longest shared border) neighbor via a region-adjacency
graph. Regions belonging to leave-as-fabric clusters are dropped. Deterministic.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

import numpy as np
from skimage.measure import label

from ..models.config import DerivedParams
from ..runner import register_stage


@dataclass
class SegmentOutput:
    labels_img: np.ndarray  # (H, W) region id per pixel, -1 = dropped / fabric
    regions: list[dict] = field(default_factory=list)  # {id, cluster_id, area_mm2}


def _adjacency(comp: np.ndarray) -> dict[int, dict[int, int]]:
    """Shared-border length between 4-adjacent components."""
    pairs = []
    for a_arr, b_arr in ((comp[:, :-1], comp[:, 1:]), (comp[:-1, :], comp[1:, :])):
        m = a_arr != b_arr
        a = a_arr[m].ravel()
        b = b_arr[m].ravel()
        lo = np.minimum(a, b)
        hi = np.maximum(a, b)
        if lo.size:
            pairs.append(np.stack([lo, hi], axis=1))
    adj: dict[int, dict[int, int]] = defaultdict(dict)
    if not pairs:
        return adj
    uniq, cnt = np.unique(np.concatenate(pairs, axis=0), axis=0, return_counts=True)
    for (lo, hi), c in zip(uniq, cnt, strict=True):
        adj[int(lo)][int(hi)] = int(c)
        adj[int(hi)][int(lo)] = int(c)
    return adj


@register_stage("segment")
def segment(
    indexed: np.ndarray,
    params: DerivedParams,
    fabric_ids: frozenset[int] = frozenset(),
    background_mask: np.ndarray | None = None,
) -> SegmentOutput:
    if background_mask is not None:
        indexed = indexed.copy()
        indexed[background_mask] = -1  # spatial surround → excluded (fabric)
    comp = label(indexed, connectivity=1, background=-1).astype(np.int64)

    lbls, counts = np.unique(comp, return_counts=True)
    area_px = {int(x): int(c) for x, c in zip(lbls, counts, strict=True)}

    # cluster id per component (value of the indexed image within it)
    flat_c = comp.ravel()
    flat_i = indexed.ravel()
    order = np.argsort(flat_c, kind="stable")
    sc = flat_c[order]
    si = flat_i[order]
    firsts = np.concatenate(([0], np.where(np.diff(sc) != 0)[0] + 1))
    cluster_of = {int(sc[f]): int(si[f]) for f in firsts}

    mm2_per_px = 1.0 / (params.px_per_mm**2)
    area_mm = {lab: area_px[lab] * mm2_per_px for lab in area_px}

    adj = _adjacency(comp)
    parent = {lab: lab for lab in area_px}

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    # Merge sub-min components (ascending area) into the neighbor root with the most
    # shared border, accumulating area on the root.
    for lab in sorted(area_px, key=lambda k: area_px[k]):
        root = find(lab)
        if area_mm[root] >= params.min_region_area_mm2:
            continue
        cand: dict[int, int] = {}
        for n, border in adj.get(lab, {}).items():
            rn = find(n)
            # Don't merge subject slivers into the excluded background (cluster -1).
            if rn != root and cluster_of.get(rn, 0) != -1:
                cand[rn] = cand.get(rn, 0) + border
        if not cand:
            continue
        best = max(cand, key=lambda k: (cand[k], area_mm[k]))
        parent[root] = best
        area_mm[best] += area_mm[root]

    # Relabel pixels to their root, emit non-fabric regions at/above min area.
    lut = np.zeros(int(comp.max()) + 1, dtype=np.int64)
    for lab in area_px:
        lut[lab] = find(lab)
    root_img = lut[comp]

    labels_img = np.full(comp.shape, -1, dtype=np.int64)
    regions: list[dict] = []
    for root in sorted({find(lab) for lab in area_px}):
        cid = cluster_of[root]
        if cid == -1 or cid in fabric_ids or area_mm[root] < params.min_region_area_mm2:
            continue
        rid = len(regions)
        regions.append({"id": rid, "cluster_id": cid, "area_mm2": float(area_mm[root])})
        labels_img[root_img == root] = rid

    return SegmentOutput(labels_img=labels_img, regions=regions)
