"""
ShuttleSlot - Gate G3: FastAPI E2E Integration, RBAC & DB Lab Demo Tests
Maps 1-to-1 to Spec-Driven Test Matrix TM-API-01 .. TM-API-07 (specs/06-test-harness.md)
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from fastapi.testclient import TestClient

from backend.app.main import app

client = TestClient(app)


def next_weekday(offset_days: int = 10) -> date:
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


def test_tm_api_01_branches_grid_register_and_login():
    res = client.get("/api/branches")
    assert res.status_code == 200
    branches = res.json()["branches"]
    assert len(branches) == 3

    play_date = next_weekday(10).isoformat()
    grid_res = client.get(f"/api/branches/1/grid?play_date={play_date}")
    assert grid_res.status_code == 200
    grid = grid_res.json()
    assert len(grid["courts"]) >= 6 and len(grid["slots"]) == 32  # Weekday 06:00-22:00 = 32 slots

    # Register new customer
    reg = client.post("/api/auth/register", json={
        "full_name": "Nguyễn Test API",
        "phone": "0907771122",
        "email": "test.api@shuttleslot.vn",
        "password": "Password123!",
    })
    assert reg.status_code == 201, reg.text
    assert "PasswordHash" not in reg.text
    assert reg.json()["access_token"]


def test_tm_api_02_guest_phone_booking_payment_lookup_and_cancel():
    play_date = next_weekday(11).isoformat()
    phone = "0906112233"

    # Guest creates booking without JWT
    create_res = client.post("/api/bookings", json={
        "branch_id": 1,
        "guest_name": "Khách Vãng Lai Online",
        "guest_phone": phone,
        "payment_term": "Prepaid",
        "slots": [{"court_id": 1, "play_date": play_date, "slot_id": 18}],
    })
    assert create_res.status_code == 201, create_res.text
    booking_id = create_res.json()["booking"]["BookingID"]

    # Confirm via BankTransfer (VietQR demo)
    pay_res = client.post(f"/api/bookings/{booking_id}/confirm-payment", json={"payment_method": "BankTransfer"})
    assert pay_res.status_code == 200, pay_res.text
    assert pay_res.json()["result"]["Status"] == "Confirmed"

    # Lookup by phone ONLY (no BookingCode required!)
    lookup_res = client.get(f"/api/bookings/lookup?phone={phone}")
    assert lookup_res.status_code == 200
    assert any(b["BookingID"] == booking_id for b in lookup_res.json()["bookings"])

    # Cancel booking >= 24h -> 100% refund
    cancel_res = client.post(f"/api/bookings/{booking_id}/cancel", json={"phone": phone, "reason": "Bận đột xuất"})
    assert cancel_res.status_code == 200
    assert cancel_res.json()["result"]["RefundRate"] == 1


def test_tm_api_03_customer_wallet_topup_voucher_and_payment():
    tok = login_token("0901000001")  # Bronze An
    headers = auth_headers(tok)

    topup = client.post("/api/me/wallet/topup", json={"amount": 500000}, headers=headers)
    assert topup.status_code == 200

    play_date = next_weekday(12).isoformat()
    bk = client.post("/api/bookings", json={
        "branch_id": 1,
        "guest_phone": "0901000001",
        "voucher_code": "WELCOME20",
        "slots": [
            {"court_id": 2, "play_date": play_date, "slot_id": 25},
            {"court_id": 2, "play_date": play_date, "slot_id": 26},
        ],
    }, headers=headers)
    assert bk.status_code == 201, bk.text
    b_data = bk.json()["booking"]
    assert b_data["VoucherDiscount"] > 0

    pay = client.post(f"/api/bookings/{b_data['BookingID']}/confirm-payment", json={"payment_method": "Wallet"}, headers=headers)
    assert pay.status_code == 200, pay.text
    assert pay.json()["result"]["PaymentStatus"] == "Paid"

    wallet = client.get("/api/me/wallet", headers=headers)
    assert wallet.status_code == 200 and len(wallet.json()["transactions"]) >= 2


def test_tm_api_04_staff_walkin_checkin_pos_rental_and_checkout():
    tok = login_token("staff_hn1")
    headers = auth_headers(tok)
    play_date = next_weekday(13).isoformat()

    wi = client.post("/api/staff/walkin-booking", json={
        "guest_name": "Khách Tại Quầy",
        "guest_phone": "0905123456",
        "payment_method": "Cash",
        "slots": [{"court_id": 3, "play_date": play_date, "slot_id": 18}],
    }, headers=headers)
    assert wi.status_code == 201, wi.text
    b_id = wi.json()["booking"]["BookingID"]
    inv_id = wi.json()["booking"]["InvoiceID"]

    # Check-in
    ci = client.post(f"/api/staff/bookings/{b_id}/checkin", headers=headers)
    assert ci.status_code == 200 and ci.json()["status"] == "CheckedIn"

    # Add POS product (Aquafina ProductID=1)
    pos_res = client.post(f"/api/staff/invoices/{inv_id}/items", json={"product_id": 1, "quantity": 2}, headers=headers)
    assert pos_res.status_code == 201, pos_res.text

    # Rent racket (ProductID=4) & return
    r_res = client.post(f"/api/staff/invoices/{inv_id}/rentals", json={"product_id": 4, "quantity": 1}, headers=headers)
    assert r_res.status_code == 201, r_res.text
    rental_id = r_res.json()["rental"]["RentalID"]

    ret_res = client.patch(f"/api/staff/rentals/{rental_id}/return", json={"rental_status": "Returned", "damage_fee": 0}, headers=headers)
    assert ret_res.status_code == 200

    # Checkout & Complete
    chk = client.post(f"/api/staff/bookings/{b_id}/checkout", json={"payment_method": "Cash"}, headers=headers)
    assert chk.status_code == 200, chk.text
    assert chk.json()["result"]["Status"] == "Completed"


def test_tm_api_05_manager_maintenance_temporal_pricing_and_analytics():
    tok = login_token("manager_hn1")
    headers = auth_headers(tok)

    # Analytics (Indexed View + Window Functions + Mean/Median/Mode/Var/Stdev)
    an = client.get("/api/manager/analytics", headers=headers)
    assert an.status_code == 200, an.text
    data = an.json()
    assert data["kpi_and_stats"]["TotalPaidInvoices"] > 0
    assert len(data["court_rankings"]) > 0
    assert len(data["daily_revenue_indexed_view"]) > 0

    # Temporal pricing history
    as_of_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
    hist = client.get(f"/api/manager/pricing/history?as_of={as_of_utc}&branch_id=1", headers=headers)
    assert hist.status_code == 200, hist.text
    assert hist.json()["count"] > 0

    # Maintenance creation (no conflict date)
    play_date = next_weekday(24).isoformat()
    m_res = client.post("/api/manager/maintenance", json={
        "court_id": 5, "maintenance_date": play_date, "start_slot_id": 8, "end_slot_id": 10, "reason": "Thay lưới mới"
    }, headers=headers)
    assert m_res.status_code == 200, m_res.text
    assert m_res.json()["maintenance"]["Status"] == "Active"


def test_tm_api_06_rbac_and_admin_pii_isolation():
    cust_tok = login_token("0901000001")
    staff_tok = login_token("staff_hn1")
    admin_tok = login_token("admin")

    assert client.get("/api/manager/analytics", headers=auth_headers(cust_tok)).status_code == 403
    assert client.get("/api/admin/branches", headers=auth_headers(staff_tok)).status_code == 403
    assert client.get("/api/me/profile", headers=auth_headers(admin_tok)).status_code == 403
    assert client.get("/api/staff/live-board", headers=auth_headers(admin_tok)).status_code == 403
    assert client.get("/api/admin/audit-logs", headers=auth_headers(admin_tok)).status_code == 200


def test_tm_api_07_db_lab_demo_endpoints():
    admin_tok = login_token("admin")
    headers = auth_headers(admin_tok)

    # 1. Concurrency test via API (N=5 bots with real SQL Server @@SPID)
    play_date = next_weekday(25).isoformat()
    cc = client.post("/api/demo/concurrency-test", json={
        "branch_id": 1, "court_id": 7, "play_date": play_date, "slot_id": 26, "bot_count": 5
    }, headers=headers)
    assert cc.status_code == 200, cc.text
    summary = cc.json()["summary"]
    assert summary["winners"] == 1 and summary["blocked"] == 4 and summary["unique_spids"] >= 2

    # 2. SQLi compare sandbox
    sqli = client.get("/api/demo/sqli-compare", params={"keyword": "' OR 1=1 --"}, headers=headers)
    assert sqli.status_code == 200, sqli.text
    assert sqli.json()["vulnerable"]["row_count"] >= 10
    assert sqli.json()["parameterized"]["row_count"] == 0

    # Block destructive payload
    bad_sqli = client.get("/api/demo/sqli-compare", params={"keyword": "'; DROP TABLE org.Courts; --"}, headers=headers)
    assert bad_sqli.status_code == 400

    # 3. Role Privacy Proof (live SQL Server EXECUTE AS USER)
    priv = client.get("/api/demo/role-privacy-proof", headers=headers)
    assert priv.status_code == 200, priv.text
    probes = priv.json()["probes"]
    assert probes[0]["allowed"] is True
    assert probes[1]["allowed"] is True
    assert probes[2]["allowed"] is False and "229" in probes[2]["sql_error"]
    assert probes[3]["allowed"] is False and "229" in probes[3]["sql_error"]
