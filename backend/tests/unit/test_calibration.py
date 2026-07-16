"""Thread-width calibration (T024)."""

from __future__ import annotations

import math

import pytest

from flosslicer.calibration import derive, strand_width_mm
from flosslicer.models import SizeMode, SizeSpec, ThreadSpec


def test_strand_width_estimates():
    assert strand_width_mm(1) == pytest.approx(0.4)
    assert strand_width_mm(2) == pytest.approx(0.7)
    assert strand_width_mm(3) == pytest.approx(1.0)
    # Monotonic increase with strand count.
    widths = [strand_width_mm(s) for s in range(1, 7)]
    assert all(b > a for a, b in zip(widths, widths[1:], strict=False))


def test_strand_width_rejects_zero():
    with pytest.raises(ValueError):
        strand_width_mm(0)


def test_derive_from_thread_width():
    size = SizeSpec(mode=SizeMode.wh, width_mm=150, height_mm=100)
    thread = ThreadSpec(strands=2)  # w = 0.7 mm
    dp = derive(size, thread, oversample_k=2.5)

    w = 0.7
    assert dp.w_mm == pytest.approx(w)
    assert dp.px_per_mm == pytest.approx(2.5 / w)
    assert dp.grid_w == round(150 * 2.5 / w)
    assert dp.grid_h == round(100 * 2.5 / w)
    assert dp.density_per_mm == pytest.approx(1.0 / (0.85 * w))
    assert dp.min_region_area_mm2 == pytest.approx((2 * w) ** 2)
    assert dp.blur_scale_mm == pytest.approx(w)
    assert dp.is_estimate is True


def test_hoop_size_yields_square_grid():
    size = SizeSpec(mode=SizeMode.hoop, hoop_diameter_mm=120)
    dp = derive(size, ThreadSpec(strands=3), oversample_k=2.0)
    assert dp.grid_w == dp.grid_h


def test_finer_thread_gives_higher_resolution():
    size = SizeSpec(mode=SizeMode.wh, width_mm=100, height_mm=100)
    coarse = derive(size, ThreadSpec(strands=6), oversample_k=2.5)
    fine = derive(size, ThreadSpec(strands=1), oversample_k=2.5)
    assert fine.px_per_mm > coarse.px_per_mm
    assert fine.min_region_area_mm2 < coarse.min_region_area_mm2
    assert not math.isnan(fine.px_per_mm)
