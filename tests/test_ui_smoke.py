"""
ShuttleSlot - Gate G4: Core UI Smoke & Zero-404 Tests (TM-UI-01)
"""
from __future__ import annotations

from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)


CORE_PAGES = [
    ("/index.html", "branch-map"),
    ("/booking.html", "booking-grid-container"),
    ("/my-bookings.html", "bookings-list"),
    ("/login.html", "demo-accounts-list"),
    ("/staff.html", "live-board-body"),
    ("/manager.html", "revChart"),
    ("/admin.html", "btn-run-cc"),
]

CORE_ASSETS = [
    "/assets/css/app.css",
    "/assets/js/api.js",
    "/assets/js/auth.js",
    "/assets/js/utils.js",
]


def test_tm_ui_01_core_pages_and_assets_serve_cleanly():
    for path, expected_dom_id in CORE_PAGES:
        res = client.get(path)
        assert res.status_code == 200, f"Failed to load {path}: {res.status_code}"
        assert expected_dom_id in res.text, f"Missing expected DOM hook '{expected_dom_id}' in {path}"

    for asset in CORE_ASSETS:
        res = client.get(asset)
        assert res.status_code == 200, f"Failed to load asset {asset}: {res.status_code}"
