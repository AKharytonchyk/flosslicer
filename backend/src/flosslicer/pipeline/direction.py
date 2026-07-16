"""Stage 5 — direction (simple mode).

Simple mode: one angle per region from PCA of the region mask (the major axis).
Flow mode (Laplace-smoothed field) is added in a later pass; the contract already
carries `mode`. Deterministic.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from ..models.config import DirectionMode
from ..models.geometry import DirectionField
from ..runner import register_stage


@dataclass
class Shape:
    angle_deg: float  # major-axis orientation (image coords, y down)
    major_std: float  # sqrt of the larger eigenvalue (px)
    minor_std: float  # sqrt of the smaller eigenvalue (px)


def pca_shape(mask: np.ndarray) -> Shape:
    """Principal-axis orientation + spread of a boolean region mask."""
    ys, xs = np.nonzero(mask)
    if xs.size < 2:
        return Shape(0.0, 1.0, 1.0)
    pts = np.stack([xs, ys]).astype(np.float64)
    pts -= pts.mean(axis=1, keepdims=True)
    cov = (pts @ pts.T) / pts.shape[1]
    evals, evecs = np.linalg.eigh(cov)
    order = np.argsort(evals)[::-1]
    evals = evals[order]
    major = evecs[:, order[0]]
    angle = math.degrees(math.atan2(float(major[1]), float(major[0])))
    return Shape(
        angle_deg=angle,
        major_std=float(math.sqrt(max(evals[0], 1e-9))),
        minor_std=float(math.sqrt(max(evals[1], 1e-9))),
    )


@register_stage("direction")
def direction_simple(shape: Shape, handle_deg: float | None = None) -> DirectionField:
    """A single flow angle for the region (its major axis), plus an optional nudge."""
    angle = shape.angle_deg + (handle_deg or 0.0)
    return DirectionField(mode=DirectionMode.simple, angle_deg=angle, handle_deg=handle_deg)


def flow_field(
    mask: np.ndarray, handle_deg: float | None = None, depth: np.ndarray | None = None
) -> np.ndarray:
    """A smooth per-pixel orientation field θ (radians) that follows the region's shape.

    Solves the Laplace equation ∇²θ = 0 on a wrap-safe double-angle representation
    (c = cos 2θ, s = sin 2θ), with Dirichlet boundary conditions set to the region's
    boundary tangent. This is the embroidery analogue of a slicer's infill-direction
    field; petals radiate, a band runs along its shape. If a depth map is supplied its
    gradient biases the interior orientation (form-following).
    """
    import numpy as _np
    from scipy import ndimage
    from scipy.sparse import lil_matrix
    from scipy.sparse.linalg import spsolve

    h, w = mask.shape
    m = mask.astype(bool)
    if m.sum() < 4:
        return _np.zeros((h, w), dtype=_np.float64)

    # Boundary = mask pixels touching a non-mask 4-neighbor.
    eroded = ndimage.binary_erosion(m, iterations=1, border_value=0)
    boundary = m & ~eroded

    # Boundary tangent from the mask normal (gradient of the smoothed mask).
    gy, gx = _np.gradient(ndimage.gaussian_filter(m.astype(float), 1.0))
    normal = _np.arctan2(gy, gx)
    tangent = normal + _np.pi / 2  # rotate 90° → along the edge
    base = 2.0 * tangent
    bc_c = _np.cos(base)
    bc_s = _np.sin(base)

    handle = _np.radians(handle_deg or 0.0)

    idx = -_np.ones((h, w), dtype=_np.int64)
    interior = m & ~boundary
    ys, xs = _np.nonzero(interior)
    for n, (y, x) in enumerate(zip(ys, xs, strict=True)):
        idx[y, x] = n
    n_unknown = len(ys)
    if n_unknown == 0:  # thin region: all boundary → use tangent directly
        field = _np.where(m, tangent, 0.0)
        return field + handle

    def solve(bc: _np.ndarray):
        a = lil_matrix((n_unknown, n_unknown))
        b = _np.zeros(n_unknown)
        for n, (y, x) in enumerate(zip(ys, xs, strict=True)):
            diag = 4.0
            for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                ny, nx = y + dy, x + dx
                if not (0 <= ny < h and 0 <= nx < w) or not m[ny, nx]:
                    diag -= 1.0  # Neumann at the outer edge (no flux)
                elif idx[ny, nx] >= 0:
                    a[n, idx[ny, nx]] = -1.0
                else:  # boundary neighbor → Dirichlet contribution
                    b[n] += bc[ny, nx]
            a[n, n] = diag
        return a.tocsr(), b

    ac, bc_rhs = solve(bc_c)
    as_, bs_rhs = solve(bc_s)
    cc = spsolve(ac, bc_rhs)
    ss = spsolve(as_, bs_rhs)

    field = _np.zeros((h, w), dtype=_np.float64)
    field[boundary] = tangent[boundary]
    for n, (y, x) in enumerate(zip(ys, xs, strict=True)):
        field[y, x] = 0.5 * math.atan2(float(ss[n]), float(cc[n]))

    if depth is not None and depth.shape == mask.shape:
        dgy, dgx = _np.gradient(depth)
        depth_ang = _np.arctan2(dgy, dgx) + _np.pi / 2
        # Blend a little toward the depth gradient direction inside the region.
        field = _np.where(m, 0.75 * field + 0.25 * depth_ang, field)

    return field + handle


def direction_flow(
    mask: np.ndarray, shape: Shape, handle_deg: float | None = None, depth: np.ndarray | None = None
) -> tuple[DirectionField, np.ndarray]:
    """Flow-mode direction: a smooth field + a representative angle for the contract."""
    field = flow_field(mask, handle_deg, depth)
    ys, xs = np.nonzero(mask)
    mean_c = float(np.cos(2 * field[ys, xs]).mean()) if len(xs) else 1.0
    mean_s = float(np.sin(2 * field[ys, xs]).mean()) if len(xs) else 0.0
    angle = math.degrees(0.5 * math.atan2(mean_s, mean_c))
    return DirectionField(mode=DirectionMode.flow, angle_deg=angle, handle_deg=handle_deg), field
