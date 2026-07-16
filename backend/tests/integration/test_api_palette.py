"""API-level palette tuning: hierarchy reuse + override persistence (US2)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from flosslicer.api.app import app

client = TestClient(app)
FIXTURE = "tests/fixtures/flower.png"


def _new_project() -> str:
    with open(FIXTURE, "rb") as f:
        r = client.post("/api/projects", files={"image": ("flower.png", f, "image/png")})
    assert r.status_code == 200
    return r.json()["project_id"]


def _cfg(n: int) -> dict:
    return {
        "size": {"mode": "wh", "width_mm": 150, "height_mm": 150},
        "thread": {"catalog": "dmc", "strands": 2},
        "target_colors": n,
        "seed": 0,
        "mode": "draft",
    }


def test_draft_and_change_n():
    pid = _new_project()
    r12 = client.post(f"/api/projects/{pid}/slice/draft", json=_cfg(12)).json()
    assert r12["requested_n"] == 12
    r8 = client.post(f"/api/projects/{pid}/slice/draft", json=_cfg(8)).json()
    assert r8["requested_n"] == 8
    assert r8["distinct_count"] <= 8


def test_fabric_override_survives_a_later_draft():
    pid = _new_project()
    client.post(f"/api/projects/{pid}/slice/draft", json=_cfg(8))
    # Mark cluster 0 as fabric.
    r = client.post(
        f"/api/projects/{pid}/palette/clusters/0/fabric", json={"leave_as_fabric": True}
    )
    c0 = next(c for c in r.json()["clusters"] if c["id"] == 0)
    assert c0["leave_as_fabric"] is True
    # A subsequent plain draft (no overrides in the body) must NOT wipe it.
    r2 = client.post(f"/api/projects/{pid}/slice/draft", json=_cfg(8)).json()
    c0b = next(c for c in r2["clusters"] if c["id"] == 0)
    assert c0b["leave_as_fabric"] is True


def test_thread_override_applies_and_persists():
    pid = _new_project()
    client.post(f"/api/projects/{pid}/slice/draft", json=_cfg(6))
    client.post(f"/api/projects/{pid}/palette/clusters/0/thread", json={"thread_code": "310"})
    r = client.post(f"/api/projects/{pid}/slice/draft", json=_cfg(6)).json()
    c0 = next(c for c in r["clusters"] if c["id"] == 0)
    eff = c0["thread_override"] or c0["thread"]
    assert eff["code"] == "310"


def test_preview_flat_available_after_draft():
    pid = _new_project()
    client.post(f"/api/projects/{pid}/slice/draft", json=_cfg(8))
    r = client.get(f"/api/projects/{pid}/preview/flat")
    assert r.status_code == 200
    assert r.headers["content-type"] == "image/png"
