"""
ShuttleSlot - Gate G4: Core UI Smoke & Zero-404 Tests (TM-UI-01)
"""
from __future__ import annotations

from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)


CORE_PAGES = [
    ("/welcome/", "film-root"),
    ("/index.html", "branch-map"),
    ("/booking.html", "booking-grid-container"),
    ("/my-bookings.html", "bookings-list"),
    ("/login.html", "demo-accounts-list"),
    ("/staff.html", "live-board-body"),
    ("/manager.html", "revChart"),
    ("/admin.html", "btn-run-cc"),
]

CORE_ASSETS = [
    "/favicon.svg",
    "/favicon.ico",
    "/site.webmanifest",
    "/assets/icons/favicon-32x32.png",
    "/assets/icons/apple-touch-icon.png",
    "/assets/icons/icon-192.png",
    "/assets/icons/icon-512.png",
    "/assets/css/app.css",
    "/assets/js/api.js",
    "/assets/js/auth.js",
    "/assets/js/utils.js",
    "/welcome/assets/css/tokens.css",
    "/welcome/assets/css/scenes.css",
    "/welcome/assets/js/main.js",
    "/welcome/assets/js/config.js",
    "/welcome/assets/js/data-bridge.js",
    "/welcome/assets/images/court-competition.jpg",
    "/welcome/assets/videos/scene-03-spin.mp4",
]


def test_tm_ui_01_core_pages_and_assets_serve_cleanly():
    root_res = client.get("/", follow_redirects=False)
    assert root_res.status_code in (302, 307), f"Expected root redirect, got {root_res.status_code}"
    assert root_res.headers.get("location") == "/welcome/"

    for path, expected_dom_id in CORE_PAGES:
        res = client.get(path)
        assert res.status_code == 200, f"Failed to load {path}: {res.status_code}"
        assert expected_dom_id in res.text, f"Missing expected DOM hook '{expected_dom_id}' in {path}"

    for asset in CORE_ASSETS:
        res = client.get(asset)
        assert res.status_code == 200, f"Failed to load asset {asset}: {res.status_code}"
