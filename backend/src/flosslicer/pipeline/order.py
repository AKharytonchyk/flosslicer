"""Stage 7 — order.

Group regions by thread color (minimise re-threading), order regions within a color by
nearest-neighbor + a light 2-opt over centroids, and assemble the ordered StitchPlan.
Deterministic (tie-breaks on region id).
"""

from __future__ import annotations

import math
from collections import defaultdict

from ..models.geometry import Region, StitchPlan
from ..models.stitch import Stitch
from ..runner import register_stage

Point = tuple[float, float]


def _centroid(region: Region) -> Point:
    xs = [p[0] for p in region.outer]
    ys = [p[1] for p in region.outer]
    return (sum(xs) / len(xs), sum(ys) / len(ys))


def _dist(a: Point, b: Point) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def _nn_order(points: list[Point]) -> list[int]:
    n = len(points)
    if n <= 2:
        return list(range(n))
    unvisited = set(range(n))
    cur = 0
    unvisited.discard(0)
    route = [0]
    while unvisited:
        nxt = min(unvisited, key=lambda i: (_dist(points[cur], points[i]), i))
        route.append(nxt)
        unvisited.discard(nxt)
        cur = nxt
    return route


def _two_opt(route: list[int], points: list[Point], passes: int = 2) -> list[int]:
    def length(r: list[int]) -> float:
        return sum(_dist(points[r[i]], points[r[i + 1]]) for i in range(len(r) - 1))

    best = route[:]
    for _ in range(passes):
        improved = False
        for i in range(1, len(best) - 1):
            for j in range(i + 1, len(best)):
                cand = best[:i] + best[i : j + 1][::-1] + best[j + 1 :]
                if length(cand) + 1e-9 < length(best):
                    best = cand
                    improved = True
        if not improved:
            break
    return best


@register_stage("order")
def order(
    regions: list[Region],
    region_stitches: dict[int, list[Stitch]],
    code_of: dict[int, str | None],
    seed: int,
    config_hash: str | None = None,
) -> StitchPlan:
    groups: dict[str, list[Region]] = defaultdict(list)
    for r in regions:
        groups[code_of.get(r.cluster_id) or "unknown"].append(r)

    ordered_ids: list[int] = []
    all_stitches: list[Stitch] = []
    totals: dict[str, int] = defaultdict(int)

    for code in sorted(groups):
        regs = groups[code]
        pts = [_centroid(r) for r in regs]
        route = _two_opt(_nn_order(pts), pts)
        for idx in route:
            r = regs[idx]
            ordered_ids.append(r.id)
            st = region_stitches.get(r.id, [])
            all_stitches.extend(st)
            totals[code] += len(st)

    color_changes = max(0, len(groups) - 1)
    return StitchPlan(
        regions=tuple(regions),
        order=tuple(ordered_ids),
        stitches=tuple(all_stitches),
        color_changes=color_changes,
        totals=dict(totals),
        config_hash=config_hash,
        seed=seed,
    )
