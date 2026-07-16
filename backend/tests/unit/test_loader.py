"""Thread catalog loader + sRGB->Lab conversion (part of T018)."""

from __future__ import annotations

import pytest

from flosslicer.palettes.loader import (
    available_catalogs,
    load_catalog,
    nearest_euclidean,
    srgb_to_lab,
)


def test_dmc_catalog_loads():
    pal = load_catalog("dmc")
    assert pal.catalog == "dmc"
    assert len(pal.threads) > 10
    codes = {t.code for t in pal.threads}
    assert "310" in codes and "B5200" in codes


def test_available_catalogs_includes_dmc():
    assert "dmc" in available_catalogs()


def test_srgb_to_lab_reference_points():
    L_black, a_black, b_black = srgb_to_lab((0, 0, 0))
    assert L_black == pytest.approx(0.0, abs=1e-6)
    L_white, _, _ = srgb_to_lab((255, 255, 255))
    assert L_white == pytest.approx(100.0, abs=0.5)


def test_nearest_euclidean_to_black_is_310():
    pal = load_catalog("dmc")
    idx = nearest_euclidean(pal, srgb_to_lab((0, 0, 0)))
    assert pal.threads[idx].code == "310"
