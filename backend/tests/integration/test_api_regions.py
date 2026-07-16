"""API full-slice + region control endpoints (US3 / T064)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from flosslicer.api.app import app

client = TestClient(app)
FIXTURE = "tests/fixtures/flower.png"


def _project_with_plan() -> str:
    with open(FIXTURE, "rb") as f:
        pid = client.post("/api/projects", files={"image": ("f.png", f, "image/png")}).json()[
            "project_id"
        ]
    cfg = {
        "size": {"mode": "wh", "width_mm": 90, "height_mm": 90},
        "thread": {"catalog": "dmc", "strands": 3},
        "target_colors": 6,
        "seed": 0,
        "mode": "full",
    }
    r = client.post(f"/api/projects/{pid}/slice/full", json=cfg).json()
    assert r["regions"] > 0 and r["stitches"] > 0
    return pid


def test_regions_listing_and_detail():
    pid = _project_with_plan()
    regions = client.get(f"/api/projects/{pid}/regions").json()
    assert len(regions) > 0
    r0 = regions[0]
    assert {"id", "cluster_id", "area_mm2", "fill_style", "stitch_count"} <= set(r0)
    detail = client.get(f"/api/projects/{pid}/regions/{r0['id']}")
    assert detail.status_code == 200
    assert detail.json()["id"] == r0["id"]


def test_region_style_override_changes_fill():
    pid = _project_with_plan()
    r = client.post(
        f"/api/projects/{pid}/regions/0/style", json={"fill_style": "french_knots"}
    ).json()
    r0 = next(x for x in r["regions"] if x["id"] == 0)
    assert r0["fill_style"] == "french_knots"


def test_region_direction_override_changes_angle():
    pid = _project_with_plan()
    before = client.get(f"/api/projects/{pid}/regions/0").json()["direction"]["angle_deg"]
    client.post(f"/api/projects/{pid}/regions/0/direction", json={"handle_deg": 25.0})
    after = client.get(f"/api/projects/{pid}/regions/0").json()["direction"]["angle_deg"]
    assert abs((after - before) - 25.0) < 1e-6


def test_simulation_preview_png():
    pid = _project_with_plan()
    r = client.get(f"/api/projects/{pid}/preview/simulation")
    assert r.status_code == 200
    assert r.headers["content-type"] == "image/png"


def test_regions_require_full_slice():
    with open(FIXTURE, "rb") as f:
        pid = client.post("/api/projects", files={"image": ("f.png", f, "image/png")}).json()[
            "project_id"
        ]
    assert client.get(f"/api/projects/{pid}/regions").status_code == 404
