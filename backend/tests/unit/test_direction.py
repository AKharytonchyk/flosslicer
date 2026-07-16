"""Direction (simple mode) + PCA shape (part of T049/T051)."""

from __future__ import annotations

import numpy as np

from flosslicer.models.config import DirectionMode
from flosslicer.pipeline.direction import direction_simple, pca_shape


def test_horizontal_bar_has_zero_ish_major_angle():
    mask = np.zeros((40, 40), dtype=bool)
    mask[18:22, 5:35] = True  # wide, short → major axis horizontal
    shape = pca_shape(mask)
    assert abs(((shape.angle_deg + 90) % 180) - 90) < 15  # ~0° or ~180°
    assert shape.major_std > shape.minor_std


def test_vertical_bar_major_axis_is_vertical():
    mask = np.zeros((40, 40), dtype=bool)
    mask[5:35, 18:22] = True
    shape = pca_shape(mask)
    assert abs((shape.angle_deg % 180) - 90) < 15  # ~90°


def test_direction_handle_offsets_angle():
    mask = np.zeros((20, 20), dtype=bool)
    mask[5:15, 5:15] = True
    shape = pca_shape(mask)
    d = direction_simple(shape, handle_deg=30.0)
    assert d.mode is DirectionMode.simple
    assert abs(d.angle_deg - (shape.angle_deg + 30.0)) < 1e-6
