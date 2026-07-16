"""API save → open → regenerate roundtrip (US5 / T079)."""

from __future__ import annotations

import io

from fastapi.testclient import TestClient

from flosslicer.api.app import app

client = TestClient(app)
FIXTURE = "tests/fixtures/flower.png"


def _cfg() -> dict:
    return {
        "size": {"mode": "wh", "width_mm": 100, "height_mm": 100},
        "thread": {"catalog": "dmc", "strands": 2},
        "target_colors": 6,
        "seed": 9,
        "mode": "full",
    }


def test_save_open_regenerate_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setenv("FLOSSLICER_CACHE", str(tmp_path))
    with open(FIXTURE, "rb") as f:
        pid = client.post("/api/projects", files={"image": ("flower.png", f, "image/png")}).json()[
            "project_id"
        ]
    orig = client.post(f"/api/projects/{pid}/slice/full", json=_cfg()).json()

    floss = client.get(f"/api/projects/{pid}/project.floss")
    assert floss.status_code == 200
    assert "attachment" in floss.headers["content-disposition"]

    reopened = client.post(
        "/api/projects/open",
        files={"file": ("project.floss", io.BytesIO(floss.content), "application/json")},
    ).json()
    assert reopened["regions"] == orig["regions"]
    assert reopened["stitches"] == orig["stitches"]

    regen = client.post(f"/api/projects/{pid}/regenerate").json()
    assert regen["stitches"] == orig["stitches"]
