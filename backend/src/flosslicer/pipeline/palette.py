"""Stage 2 — palette.

Build a COLOR HIERARCHY once (over-segment with k-means, then pixel-weighted
agglomerative merging in Lab), so cutting at any N is instant and MONOTONE
(16→8 merges existing clusters, never reshuffles). Snap each cut cluster to the
nearest real thread by CIEDE2000 (KD-tree Euclidean prefilter + exact re-rank),
detect collisions, and report the TRUE distinct thread count.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.spatial import cKDTree
from skimage.color import deltaE_ciede2000
from sklearn.cluster import KMeans

from ..models.color import (
    ColorHierarchy,
    HierarchyLeaf,
    HierarchyMerge,
    PaletteCluster,
    PaletteResult,
    ThreadPalette,
)
from ..models.config import Overrides, RunConfig
from ..rng import generator_for
from ..runner import register_stage

_OVERSAMPLE_DEFAULT = 48
_KMEANS_FIT_CAP = 20000  # subsample cap for speed (deterministic under seed)


@dataclass
class Hierarchy:
    base_centers: np.ndarray  # (M, 3) Lab
    base_weights: np.ndarray  # (M,) pixel fractions
    base_labels: np.ndarray  # (H*W,) per-pixel base cluster id
    grid_shape: tuple[int, int]  # (H, W)
    merge_leaf_pairs: list[tuple[int, int]]  # representative-leaf unions, in order
    model: ColorHierarchy


@dataclass
class PaletteOutput:
    result: PaletteResult
    indexed: np.ndarray  # (H, W) cut-cluster id per pixel
    cluster_lab: np.ndarray  # (n, 3) Lab centroid per cut cluster
    background_mask: np.ndarray | None = None  # (H, W) bool: flat surround → fabric


def _agglomerate(
    centers: np.ndarray, weights: np.ndarray
) -> tuple[list[tuple[int, int]], list[HierarchyMerge]]:
    """Weighted agglomerative merging by nearest Euclidean Lab distance."""
    m = len(centers)
    active = [
        {"c": centers[i].astype(np.float64), "w": float(weights[i]), "rep": i, "node": i}
        for i in range(m)
    ]
    next_node = m
    leaf_pairs: list[tuple[int, int]] = []
    merges: list[HierarchyMerge] = []

    while len(active) > 1:
        best_d = np.inf
        bi = bj = -1
        for i in range(len(active)):
            ci = active[i]["c"]
            for j in range(i + 1, len(active)):
                d = float(np.linalg.norm(ci - active[j]["c"]))
                if d < best_d:
                    best_d, bi, bj = d, i, j
        a, b = active[bi], active[bj]
        w = a["w"] + b["w"]
        c = (a["c"] * a["w"] + b["c"] * b["w"]) / w if w > 0 else (a["c"] + b["c"]) / 2.0
        rep = min(a["rep"], b["rep"])
        leaf_pairs.append((a["rep"], b["rep"]))
        merges.append(
            HierarchyMerge(child_a=a["node"], child_b=b["node"], parent=next_node, distance=best_d)
        )
        new = {"c": c, "w": w, "rep": rep, "node": next_node}
        next_node += 1
        del active[bj]
        del active[bi]
        active.append(new)

    return leaf_pairs, merges


@register_stage("palette")
def build_hierarchy(
    lab: np.ndarray, cfg: RunConfig, oversample: int = _OVERSAMPLE_DEFAULT
) -> Hierarchy:
    """Over-segment colors and build the monotone merge dendrogram (once)."""
    h, w = lab.shape[:2]
    pixels = lab.reshape(-1, 3).astype(np.float64)
    n_px = len(pixels)

    rng = generator_for(cfg.seed, "palette")
    fit_data = pixels
    if n_px > _KMEANS_FIT_CAP:
        idx = rng.choice(n_px, _KMEANS_FIT_CAP, replace=False)
        fit_data = pixels[idx]

    m = int(min(oversample, len(np.unique(fit_data, axis=0)), len(fit_data)))
    m = max(1, m)
    km = KMeans(n_clusters=m, random_state=cfg.seed, n_init=4).fit(fit_data)
    labels_all = km.predict(pixels)

    # Drop empty clusters and compact the label space.
    present = np.unique(labels_all)
    remap = {int(old): new for new, old in enumerate(present)}
    base_labels = np.array([remap[int(x)] for x in labels_all], dtype=np.int64)
    centers = km.cluster_centers_[present]
    counts = np.bincount(base_labels, minlength=len(present)).astype(np.float64)
    weights = counts / counts.sum()

    leaf_pairs, model_merges = _agglomerate(centers, weights)
    model = ColorHierarchy(
        leaves=tuple(
            HierarchyLeaf(lab=tuple(float(v) for v in centers[i]), weight=float(weights[i]))
            for i in range(len(centers))
        ),
        merges=tuple(model_merges),
    )
    return Hierarchy(
        base_centers=centers,
        base_weights=weights,
        base_labels=base_labels,
        grid_shape=(h, w),
        merge_leaf_pairs=leaf_pairs,
        model=model,
    )


def cut_labels(hierarchy: Hierarchy, n: int) -> np.ndarray:
    """Per-base-leaf cluster id (0..n-1) for a cut at n clusters. Monotone in n."""
    m = len(hierarchy.base_centers)
    n = max(1, min(n, m))
    parent = list(range(m))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b in hierarchy.merge_leaf_pairs[: m - n]:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    order: dict[int, int] = {}
    leaf_cluster = np.empty(m, dtype=np.int64)
    for leaf in range(m):
        r = find(leaf)
        if r not in order:
            order[r] = len(order)
        leaf_cluster[leaf] = order[r]
    return leaf_cluster


def _background_mask(
    indexed: np.ndarray, ncl: int, min_border_frac: float = 0.55
) -> np.ndarray | None:
    """Spatial mask of the flat surround: the border-CONNECTED region of the cluster
    that dominates the image border. Same-colored areas INSIDE the subject (e.g. a
    sea that matches the background hue) are NOT included — they stay stitched.
    """
    if indexed.size == 0 or ncl <= 1:
        return None
    border = np.concatenate([indexed[0, :], indexed[-1, :], indexed[:, 0], indexed[:, -1]])
    vals, counts = np.unique(border, return_counts=True)
    top = int(counts.argmax())
    if counts[top] / border.size < min_border_frac:
        return None
    bg_cluster = int(vals[top])

    from scipy import ndimage

    labeled, _ = ndimage.label(indexed == bg_cluster)
    border_labels = set(labeled[0, :]) | set(labeled[-1, :])
    border_labels |= set(labeled[:, 0]) | set(labeled[:, -1])
    border_labels.discard(0)
    if not border_labels:
        return None
    return np.isin(labeled, list(border_labels))


def cut_and_snap(
    hierarchy: Hierarchy,
    n: int,
    palette: ThreadPalette,
    overrides: Overrides | None = None,
    requested_n: int | None = None,
    auto_background: bool = False,
) -> PaletteOutput:
    """Cut the hierarchy at n and snap each cluster to the nearest DMC thread."""
    overrides = overrides or Overrides()
    requested_n = requested_n if requested_n is not None else n

    leaf_cluster = cut_labels(hierarchy, n)
    ncl = int(leaf_cluster.max()) + 1

    indexed = leaf_cluster[hierarchy.base_labels].reshape(hierarchy.grid_shape)
    background_mask = _background_mask(indexed, ncl) if auto_background else None

    cluster_w = np.zeros(ncl, dtype=np.float64)
    cluster_lab = np.zeros((ncl, 3), dtype=np.float64)
    for leaf in range(len(hierarchy.base_centers)):
        cid = int(leaf_cluster[leaf])
        wt = hierarchy.base_weights[leaf]
        cluster_w[cid] += wt
        cluster_lab[cid] += hierarchy.base_centers[leaf] * wt
    for cid in range(ncl):
        if cluster_w[cid] > 0:
            cluster_lab[cid] /= cluster_w[cid]

    # Coverage counts only STITCHED pixels (background surround excluded), so the
    # shopping list reflects what is actually stitched, not the fabric.
    total_px = indexed.size
    stitched = indexed[~background_mask] if background_mask is not None else indexed.ravel()
    cov_counts = np.bincount(stitched.ravel(), minlength=ncl).astype(np.float64)
    coverage = cov_counts / total_px

    catalog_lab = np.array([t.lab for t in palette.threads], dtype=np.float64)
    by_code = {t.code: t for t in palette.threads}
    tree = cKDTree(catalog_lab)
    k = int(min(8, len(palette.threads)))

    clusters: list[PaletteCluster] = []
    for cid in range(ncl):
        ov = overrides.clusters.get(cid)
        # Auto-background is spatial (handled via background_mask); the cluster fabric
        # flag is only the maker's explicit "leave this color as fabric" choice.
        fabric = bool(ov.leave_as_fabric) if ov is not None else False
        centroid = cluster_lab[cid]
        thread = None
        override_thread = None
        delta_e = None

        if not fabric:
            _, idxs = tree.query(centroid, k=k)
            idxs = np.atleast_1d(idxs).astype(int)
            cand = catalog_lab[idxs]
            de = deltaE_ciede2000(np.tile(centroid, (len(idxs), 1)), cand)
            best = int(np.argmin(de))
            delta_e = float(de[best])
            thread = palette.threads[int(idxs[best])]
            if ov and ov.thread_code:
                override_thread = by_code.get(ov.thread_code)

        clusters.append(
            PaletteCluster(
                id=cid,
                lab_centroid=(float(centroid[0]), float(centroid[1]), float(centroid[2])),
                coverage=float(coverage[cid]),
                thread=thread,
                thread_override=override_thread,
                match_delta_e=delta_e,
                leave_as_fabric=fabric,
            )
        )

    # Collisions + true distinct count over the effective (non-fabric) threads.
    code_to_cids: dict[str, list[int]] = {}
    for c in clusters:
        t = c.effective_thread
        if t is not None:
            code_to_cids.setdefault(t.code, []).append(c.id)
    collisions = tuple(tuple(cids) for cids in code_to_cids.values() if len(cids) > 1)
    distinct = len(code_to_cids)

    result = PaletteResult(
        clusters=tuple(clusters),
        requested_n=requested_n,
        distinct_count=distinct,
        collisions=collisions,
        hierarchy=hierarchy.model,
    )
    return PaletteOutput(
        result=result, indexed=indexed, cluster_lab=cluster_lab, background_mask=background_mask
    )


def build_palette(
    lab: np.ndarray, cfg: RunConfig, palette: ThreadPalette, oversample: int = _OVERSAMPLE_DEFAULT
) -> PaletteOutput:
    """Convenience: build the hierarchy and cut+snap at cfg.target_colors."""
    hierarchy = build_hierarchy(lab, cfg, oversample=oversample)
    return cut_and_snap(
        hierarchy,
        cfg.target_colors,
        palette,
        cfg.overrides,
        cfg.target_colors,
        auto_background=cfg.auto_background,
    )


def prep_signature(cfg: RunConfig) -> dict:
    """The config fields the hierarchy depends on (NOT target_colors or overrides).

    Two configs with the same signature can reuse a cached hierarchy — so changing N
    or a per-cluster override re-cuts instantly (palette-down only), while changing
    size/thread/oversample/seed forces a rebuild (the heavier re-slice).
    """
    return {
        "size": cfg.size.model_dump(),
        "thread": cfg.thread.model_dump(),
        "oversample_k": cfg.oversample_k,
        "seed": cfg.seed,
        "enrich": cfg.enrich.model_dump(mode="json"),  # matte changes the Lab image
    }


def match_quality(delta_e: float | None) -> str:
    """Human label for a CIEDE2000 match distance (an estimate)."""
    if delta_e is None:
        return "n/a"
    if delta_e <= 1.0:
        return "excellent"
    if delta_e <= 3.0:
        return "very good"
    if delta_e <= 6.0:
        return "good"
    if delta_e <= 10.0:
        return "fair"
    return "approx"
