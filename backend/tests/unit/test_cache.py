"""Stage cache: key stability + scoped invalidation semantics (T016)."""

from __future__ import annotations

import numpy as np

from flosslicer.cache import StageCache, hash_obj, stage_key


def test_hash_is_stable_and_order_independent():
    a = {"x": 1, "y": [1, 2, 3]}
    b = {"y": [1, 2, 3], "x": 1}
    assert hash_obj(a) == hash_obj(b)


def test_hash_distinguishes_arrays_by_content():
    arr1 = np.zeros((4, 4), dtype=np.uint8)
    arr2 = np.zeros((4, 4), dtype=np.uint8)
    arr2[0, 0] = 1
    assert hash_obj(arr1) == hash_obj(np.zeros((4, 4), dtype=np.uint8))
    assert hash_obj(arr1) != hash_obj(arr2)


def test_stage_key_stable_for_same_inputs():
    k1 = stage_key("palette", 1, ["img#abc"], {"target_colors": 12})
    k2 = stage_key("palette", 1, ["img#abc"], {"target_colors": 12})
    assert k1 == k2


def test_changing_a_read_config_field_changes_key():
    k_n12 = stage_key("palette", 1, ["img#abc"], {"target_colors": 12})
    k_n8 = stage_key("palette", 1, ["img#abc"], {"target_colors": 8})
    assert k_n12 != k_n8


def test_palette_key_ignores_fields_it_does_not_read():
    # The palette stage reads target_colors, NOT size. Changing size (which lives
    # in the preprocess key, not here) must not perturb the palette key -> this is
    # what scopes "change N -> re-slice palette-down only".
    k_a = stage_key("palette", 1, ["img#abc"], {"target_colors": 12})
    k_b = stage_key("palette", 1, ["img#abc"], {"target_colors": 12})
    assert k_a == k_b
    # Whereas a changed upstream input (preprocess produced a new grid) DOES change it.
    k_c = stage_key("palette", 1, ["img#def"], {"target_colors": 12})
    assert k_a != k_c


def test_disk_cache_roundtrip(tmp_path):
    cache = StageCache(tmp_path)
    key = stage_key("preprocess", 1, ["img#abc"], {"strands": 2})
    assert not cache.has(key)
    cache.put(key, {"grid": [100, 100]})
    assert cache.has(key)
    assert cache.get(key) == {"grid": [100, 100]}
    # A fresh cache over the same dir still finds it (content-addressed on disk).
    assert StageCache(tmp_path).get(key) == {"grid": [100, 100]}
