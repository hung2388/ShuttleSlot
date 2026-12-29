"""
ShuttleSlot - Member C Automated Tests:
- All 5 reporting endpoints in backend/app/routers/reports_c.py (filters + RBAC + Admin PII 403)
- 10-bot API concurrency proof (1 winner, 9 blocked, 10 distinct SQL Server @@SPIDs) with cleanup
- Smoke check for Member C's 3 extra HTML pages (about, pricing, profile)
"""
from __future__ import annotations

from datetime import date, timedelta

from fastapi.testclient import TestClient

from backend.app.db.session import get_raw_pyodbc_conn
from backend.app.main import app

client = TestClient(app)


def next_weekday(offset_days: int = 35) -> date:
    d = date.today() + timedelta(days=offset_days)
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return d


def login_token(identifier: str, password: str = "Password123!") -> str:
    res = client.post("/api/auth/login", json={"identifier": identifier, "password": password})
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def cleanup_booking(booking_id: int) -> None:
    conn = get_raw_pyodbc_conn(autocommit=True)
    try:
        cur = conn.cursor()
        cur.execute(
            "DELETE FROM booking.Payments WHERE InvoiceID IN (SELECT InvoiceID FROM booking.Invoices WHERE BookingID = ?)",
            (booking_id,),
        )
        cur.execute("DELETE FROM booking.Invoices WHERE BookingID = ?", (booking_id,))
        cur.execute("DELETE FROM booking.BookingSlots WHERE BookingID = ?", (booking_id,))
        cur.execute("DELETE FROM booking.Bookings WHERE BookingID = ?", (booking_id,))
        cur.close()
    finally:
        conn.close()


def test_reports_c_court_catalog_public_and_filters():
    res_all = client.get("/api/reports/court-catalog")
    assert res_all.status_code == 200, res_all.text
    body_all = res_all.json()
    assert body_all["view"] == "analytics.vw_BranchCourtCatalog"
    assert body_all["count"] == len(body_all["items"]) > 0

    res_branch = client.get("/api/reports/court-catalog", params={"branch_id": 1})
    assert res_branch.status_code == 200, res_branch.text
    assert res_branch.json()["count"] > 0
    assert all(item["BranchID"] == 1 for item in res_branch.json()["items"])

    res_vip_ac = client.get(
        "/api/reports/court-catalog",
        params={"court_type": "VIP", "has_ac": "true"},
    )
    assert res_vip_ac.status_code == 200, res_vip_ac.text
    for item in res_vip_ac.json()["items"]:
        assert item["CourtType"] == "VIP"
        assert bool(item["HasAC"]) is True

    res_bad = client.get("/api/reports/court-catalog", params={"court_type": "InvalidType"})
    assert res_bad.status_code == 422


def test_reports_c_customer_booking_history_rbac_and_filters():
    # Unauthenticated -> 401
    assert client.get("/api/reports/customer-booking-history").status_code == 401

    cust_hdr = auth_headers(login_token("0901000001"))
    staff_hdr = auth_headers(login_token("staff_hn1"))
    mgr_hdr = auth_headers(login_token("manager_hn1"))
    admin_hdr = auth_headers(login_token("admin"))

    # Customer & Admin MUST be blocked (Admin cannot read customer PII)
    assert client.get("/api/reports/customer-booking-history", headers=cust_hdr).status_code == 403
    assert client.get("/api/reports/customer-booking-history", headers=admin_hdr).status_code == 403

    # Staff & Manager allowed
    res_staff = client.get("/api/reports/customer-booking-history", params={"top": 10}, headers=staff_hdr)
    assert res_staff.status_code == 200, res_staff.text
    body_staff = res_staff.json()
    assert body_staff["view"] == "analytics.vw_CustomerBookingHistory"
    assert body_staff["count"] == len(body_staff["items"]) <= 10
    assert body_staff["count"] > 0

    res_mgr = client.get(
        "/api/reports/customer-booking-history",
        params={"customer_id": 1, "booking_status": "Completed", "payment_status": "Paid", "top": 20},
        headers=mgr_hdr,
    )
    assert res_mgr.status_code == 200, res_mgr.text
    for item in res_mgr.json()["items"]:
        assert item["CustomerID"] == 1
        assert item["BookingStatus"] == "Completed"
        assert item["PaymentStatus"] == "Paid"


def test_reports_c_low_stock_rbac_and_filters():
    assert client.get("/api/reports/low-stock").status_code == 401

    cust_hdr = auth_headers(login_token("0901000001"))
    staff_hdr = auth_headers(login_token("staff_hn1"))
    mgr_hdr = auth_headers(login_token("manager_hn1"))
    admin_hdr = auth_headers(login_token("admin"))

    assert client.get("/api/reports/low-stock", headers=cust_hdr).status_code == 403
    assert client.get("/api/reports/low-stock", headers=admin_hdr).status_code == 403

    res_staff = client.get("/api/reports/low-stock", headers=staff_hdr)
    assert res_staff.status_code == 200, res_staff.text
    body = res_staff.json()
    assert body["view"] == "analytics.vw_LowStockAlert"
    assert body["count"] == len(body["items"])

    res_filt = client.get(
        "/api/reports/low-stock",
        params={"branch_id": 1, "category": "Beverage"},
        headers=mgr_hdr,
    )
    assert res_filt.status_code == 200, res_filt.text
    for item in res_filt.json()["items"]:
        assert item["BranchID"] == 1
        assert item["Category"] == "Beverage"
        assert item["StockQuantity"] <= item["ReorderLevel"]


def test_reports_c_top_products_rbac_and_filters():
    assert client.get("/api/reports/top-products").status_code == 401

    cust_hdr = auth_headers(login_token("0901000001"))
    staff_hdr = auth_headers(login_token("staff_hn1"))
    mgr_hdr = auth_headers(login_token("manager_hn1"))
    admin_hdr = auth_headers(login_token("admin"))

    assert client.get("/api/reports/top-products", headers=cust_hdr).status_code == 403
    assert client.get("/api/reports/top-products", headers=admin_hdr).status_code == 403

    res_staff = client.get("/api/reports/top-products", params={"top": 5}, headers=staff_hdr)
    assert res_staff.status_code == 200, res_staff.text
    body = res_staff.json()
    assert body["view"] == "analytics.vw_TopSellingProducts"
    assert body["count"] == len(body["items"]) <= 5
    revenues = [float(i["TotalRevenue"]) for i in body["items"]]
    assert revenues == sorted(revenues, reverse=True)

    res_filt = client.get(
        "/api/reports/top-products",
        params={"branch_id": 1, "category": "Beverage", "top": 10},
        headers=mgr_hdr,
    )
    assert res_filt.status_code == 200, res_filt.text
    for item in res_filt.json()["items"]:
        assert item["BranchID"] == 1
        assert item["Category"] == "Beverage"


def test_reports_c_voucher_stats_rbac_and_filters():
    assert client.get("/api/reports/voucher-stats").status_code == 401

    cust_hdr = auth_headers(login_token("0901000001"))
    staff_hdr = auth_headers(login_token("staff_hn1"))
    mgr_hdr = auth_headers(login_token("manager_hn1"))
    admin_hdr = auth_headers(login_token("admin"))

    # Only Manager is allowed
    assert client.get("/api/reports/voucher-stats", headers=cust_hdr).status_code == 403
    assert client.get("/api/reports/voucher-stats", headers=staff_hdr).status_code == 403
    assert client.get("/api/reports/voucher-stats", headers=admin_hdr).status_code == 403

    res_all = client.get("/api/reports/voucher-stats", headers=mgr_hdr)
    assert res_all.status_code == 200, res_all.text
    body = res_all.json()
    assert body["view"] == "analytics.vw_VoucherEffectiveness"
    assert body["count"] == len(body["items"]) > 0

    res_active = client.get(
        "/api/reports/voucher-stats",
        params={"is_active": "true", "top": 5},
        headers=mgr_hdr,
    )
    assert res_active.status_code == 200, res_active.text
    assert res_active.json()["count"] <= 5
    for item in res_active.json()["items"]:
        assert bool(item["IsActive"]) is True


def test_demo_concurrency_10_bots_distinct_spids_with_cleanup():
    admin_hdr = auth_headers(login_token("admin"))
    play_date = next_weekday(40).isoformat()
    winner_booking_id: int | None = None
    try:
        res = client.post(
            "/api/demo/concurrency-test",
            json={
                "branch_id": 1,
                "court_id": 7,
                "play_date": play_date,
                "slot_id": 28,
                "bot_count": 10,
            },
            headers=admin_hdr,
        )
        assert res.status_code == 200, res.text
        data = res.json()
        summary = data["summary"]
        results = data["results"]

        winners = [r for r in results if r["status"] == "SUCCESS"]
        blocked = [r for r in results if r["status"] == "BLOCKED"]
        spids = {r["spid"] for r in results if r["spid"] is not None}

        if winners and winners[0].get("data"):
            winner_booking_id = winners[0]["data"].get("BookingID")

        assert summary["bot_count"] == 10
        assert summary["winners"] == 1 and len(winners) == 1
        assert summary["blocked"] == 9 and len(blocked) == 9
        assert summary["unique_spids"] == 10 and len(spids) == 10
        assert all("SLOT_ALREADY_BOOKED" in r["error_code"] for r in blocked)
    finally:
        if winner_booking_id is not None:
            cleanup_booking(winner_booking_id)


def test_reports_c_staff_branch_scoping_and_temporal_timestamp_validation():
    staff_hdr = auth_headers(login_token("staff_hn1"))  # BranchID = 1
    mgr_hdr = auth_headers(login_token("manager_hn1"))

    # Staff cannot request another branch's reports
    for path in (
        "/api/reports/customer-booking-history",
        "/api/reports/low-stock",
        "/api/reports/top-products",
    ):
        res_other = client.get(path, params={"branch_id": 2}, headers=staff_hdr)
        assert res_other.status_code == 403, f"Expected 403 on {path} for branch 2, got {res_other.status_code}"

        res_own = client.get(path, headers=staff_hdr)
        assert res_own.status_code == 200, res_own.text
        for item in res_own.json()["items"]:
            assert item["BranchID"] == 1, f"Cross-branch leak on {path}: {item}"

    # Temporal AS OF accepts ISO Z suffix and returns 400 on malformed timestamp
    res_z = client.get(
        "/api/manager/pricing/history",
        params={"as_of": "2026-12-28T00:00:00Z", "branch_id": 1},
        headers=mgr_hdr,
    )
    assert res_z.status_code == 200, res_z.text

    res_bad_ts = client.get(
        "/api/manager/pricing/history",
        params={"as_of": "not-a-timestamp", "branch_id": 1},
        headers=mgr_hdr,
    )
    assert res_bad_ts.status_code == 400, res_bad_ts.text
    assert res_bad_ts.json()["detail"]["error_code"] == "INVALID_TIMESTAMP"

    # Non-existent PricingRuleID must return 404 instead of 200/500
    res_missing_price = client.put(
        "/api/manager/pricing",
        json={"pricing_rule_id": 999999, "price_per_slot": 50000},
        headers=mgr_hdr,
    )
    assert res_missing_price.status_code == 404, res_missing_price.text


def test_member_c_extra_pages_serve_cleanly():
    for path, marker in [
        ("/about.html", "ss-navbar"),
        ("/pricing.html", "pricing-branch"),
        ("/profile.html", "ss-navbar"),
    ]:
        res = client.get(path)
        assert res.status_code == 200, f"Failed to load {path}: {res.status_code}"
        assert marker in res.text, f"Missing marker '{marker}' in {path}"
