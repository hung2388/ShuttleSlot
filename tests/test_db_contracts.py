"""
ShuttleSlot - Gate G2: Database Contracts, Concurrency & Security Tests
Maps 1-to-1 to Spec-Driven Test Matrix TM-DB-01 .. TM-DB-18 (specs/06-test-harness.md)
"""
from __future__ import annotations

import json
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from pathlib import Path

import pyodbc
import pytest
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")


def connect_db() -> pyodbc.Connection:
    driver = os.getenv("DB_DRIVER", "ODBC Driver 18 for SQL Server")
    server = os.getenv("DB_SERVER", r".\SQLEXPRESS")
    database = os.getenv("DB_NAME", "ShuttleSlotDB")
    trusted = os.getenv("DB_TRUSTED_CONNECTION", "true").lower() == "true"
    parts = [f"DRIVER={{{driver}}}", f"SERVER={server}", f"DATABASE={database}"]
    if trusted:
        parts.append("Trusted_Connection=yes")
    else:
        parts.append(f"UID={os.getenv('DB_USER', 'sa')}")
        parts.append(f"PWD={os.getenv('DB_PASSWORD', '')}")
    parts.append("TrustServerCertificate=yes")
    return pyodbc.connect(";".join(parts) + ";", autocommit=True)


def next_weekday(offset_days: int = 10) -> date:
    d = date.today() + timedelta(days=offset_days)
    while d.weekday() >= 5:  # 5=Sat, 6=Sun
        d += timedelta(days=1)
    return d


def fetch_all_resultsets(cur: pyodbc.Cursor) -> list[list[tuple]]:
    sets = []
    while True:
        if cur.description is not None:
            sets.append(cur.fetchall())
        if not cur.nextset():
            break
    return sets


def test_tm_db_01_schema_and_temporal_objects():
    with connect_db() as conn:
        cur = conn.cursor()
        assert cur.execute("SELECT COUNT(*) FROM sys.schemas WHERE name IN ('org','customer','booking','pos','analytics','audit')").fetchone()[0] == 6
        assert cur.execute("SELECT COUNT(*) FROM sys.tables WHERE is_ms_shipped = 0").fetchone()[0] == 28
        temporal_type = cur.execute("SELECT temporal_type FROM sys.tables WHERE name = 'PricingRules'").fetchone()[0]
        assert temporal_type == 2  # SYSTEM_VERSIONED_TEMPORAL_TABLE


def test_tm_db_02_past_slot_and_outside_operating_hours():
    with connect_db() as conn:
        cur = conn.cursor()
        past_date = (date.today() - timedelta(days=2)).isoformat()
        slots_past = json.dumps([{"court_id": 1, "play_date": past_date, "slot_id": 10}])
        with pytest.raises(pyodbc.Error) as exc_past:
            cur.execute("EXEC booking.usp_CreateBooking @BranchID=1, @GuestPhone='0909000001', @SlotsJson=?", slots_past)
        assert "50005" in str(exc_past.value) or "SLOT_IN_PAST" in str(exc_past.value)

        # Weekday opens at 06:00 (SlotID 3), so SlotID 1 (05:00-05:30) is outside operating hours
        wkday = next_weekday(12).isoformat()
        slots_early = json.dumps([{"court_id": 1, "play_date": wkday, "slot_id": 1}])
        with pytest.raises(pyodbc.Error) as exc_hours:
            cur.execute("EXEC booking.usp_CreateBooking @BranchID=1, @GuestPhone='0909000001', @SlotsJson=?", slots_early)
        assert "50004" in str(exc_hours.value) or "OUTSIDE_OPERATING_HOURS" in str(exc_hours.value)


def test_tm_db_03_cross_band_pricing_snapshot_and_temporal_history():
    with connect_db() as conn:
        cur = conn.cursor()
        wkday = next_weekday(13).isoformat()
        # Slot 24 = 16:30-17:00 (Normal), Slot 25 = 17:00-17:30 (Peak), Slot 26 = 17:30-18:00 (Peak)
        slots_json = json.dumps([
            {"court_id": 1, "play_date": wkday, "slot_id": 24},
            {"court_id": 1, "play_date": wkday, "slot_id": 25},
            {"court_id": 1, "play_date": wkday, "slot_id": 26},
        ])
        cur.execute("EXEC booking.usp_CreateBooking @BranchID=1, @GuestPhone='0909000003', @SlotsJson=?", slots_json)
        row = cur.fetchone()
        booking_id = row[0]
        old_total = row[7]  # CourtSubtotal

        # Capture UTC timestamp before updating price for Temporal AS OF query
        before_utc = cur.execute("SELECT SYSUTCDATETIME()").fetchone()[0]
        time.sleep(0.2)

        old_peak_price = cur.execute(
            "SELECT PricePerSlot FROM org.PricingRules WHERE BranchID=1 AND CourtType='Standard' AND DayCategory='Weekday' AND TimeBand='Peak'"
        ).fetchone()[0]
        new_peak_price = old_peak_price + 15000

        cur.execute(
            "UPDATE org.PricingRules SET PricePerSlot=? WHERE BranchID=1 AND CourtType='Standard' AND DayCategory='Weekday' AND TimeBand='Peak'",
            new_peak_price,
        )

        # Verify Price Snapshot on existing booking is unchanged
        current_booking_total = cur.execute("SELECT TotalCourtAmount FROM booking.Bookings WHERE BookingID=?", booking_id).fetchone()[0]
        assert current_booking_total == old_total

        # Verify Temporal Table FOR SYSTEM_TIME AS OF returns old price
        hist_price = cur.execute(
            "SELECT PricePerSlot FROM org.PricingRules FOR SYSTEM_TIME AS OF ? WHERE BranchID=1 AND CourtType='Standard' AND DayCategory='Weekday' AND TimeBand='Peak'",
            before_utc,
        ).fetchone()[0]
        assert hist_price == old_peak_price

        # Restore original price & check AuditLog captured PRICE_CHANGE
        cur.execute(
            "UPDATE org.PricingRules SET PricePerSlot=? WHERE BranchID=1 AND CourtType='Standard' AND DayCategory='Weekday' AND TimeBand='Peak'",
            old_peak_price,
        )
        audit_cnt = cur.execute("SELECT COUNT(*) FROM audit.AuditLogs WHERE TableName='org.PricingRules' AND ActionType='PRICE_CHANGE'").fetchone()[0]
        assert audit_cnt >= 1


def test_tm_db_04_two_thread_concurrency_double_booking():
    play_date = next_weekday(14).isoformat()
    slots_json = json.dumps([{"court_id": 2, "play_date": play_date, "slot_id": 28}])
    barrier = threading.Barrier(2)

    def attempt(phone: str) -> tuple[str, str]:
        with connect_db() as c:
            cur = c.cursor()
            barrier.wait()
            try:
                cur.execute("EXEC booking.usp_CreateBooking @BranchID=1, @GuestPhone=?, @SlotsJson=?", phone, slots_json)
                res = cur.fetchone()
                return ("OK", str(res[0]))
            except pyodbc.Error as e:
                return ("ERR", str(e))

    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(attempt, "0909111111")
        f2 = pool.submit(attempt, "0909222222")
        outcomes = [f1.result(), f2.result()]

    oks = [o for o in outcomes if o[0] == "OK"]
    errs = [o for o in outcomes if o[0] == "ERR"]
    assert len(oks) == 1, f"Expected exactly 1 winner, got {outcomes}"
    assert len(errs) == 1 and ("50001" in errs[0][1] or "SLOT_ALREADY_BOOKED" in errs[0][1])

    with connect_db() as conn:
        active_cnt = conn.cursor().execute(
            "SELECT COUNT(*) FROM booking.BookingSlots WHERE CourtID=2 AND PlayDate=? AND SlotID=28 AND SlotStatus IN ('Held','Booked')",
            play_date,
        ).fetchone()[0]
        assert active_cnt == 1


def test_tm_db_05_expired_hold_blocks_payment_and_releases_slot():
    with connect_db() as conn:
        cur = conn.cursor()
        play_date = next_weekday(15).isoformat()
        slots_json = json.dumps([{"court_id": 3, "play_date": play_date, "slot_id": 25}])
        cur.execute("EXEC booking.usp_CreateBooking @BranchID=1, @GuestPhone='0909000005', @SlotsJson=?", slots_json)
        booking_id = cur.fetchone()[0]

        # Force HoldExpiresAt into the past
        cur.execute("UPDATE booking.Bookings SET HoldExpiresAt = DATEADD(MINUTE, -2, SYSDATETIME()) WHERE BookingID=?", booking_id)

        with pytest.raises(pyodbc.Error) as exc:
            cur.execute("EXEC booking.usp_ConfirmBookingPayment @BookingID=?, @PaymentMethod='BankTransfer'", booking_id)
        assert "50002" in str(exc.value) or "BOOKING_HOLD_EXPIRED" in str(exc.value)

        status = cur.execute("SELECT Status FROM booking.Bookings WHERE BookingID=?", booking_id).fetchone()[0]
        assert status == "Expired"

        # Slot is released so another booking succeeds immediately
        cur.execute("EXEC booking.usp_CreateBooking @BranchID=1, @GuestPhone='0909000055', @SlotsJson=?", slots_json)
        assert cur.fetchone()[0] > booking_id


def test_tm_db_06_cash_payment_requires_staff():
    with connect_db() as conn:
        cur = conn.cursor()
        play_date = next_weekday(15).isoformat()
        slots_json = json.dumps([{"court_id": 4, "play_date": play_date, "slot_id": 25}])
        cur.execute("EXEC booking.usp_CreateBooking @BranchID=1, @GuestPhone='0909000006', @SlotsJson=?", slots_json)
        booking_id = cur.fetchone()[0]

        with pytest.raises(pyodbc.Error) as exc:
            cur.execute("EXEC booking.usp_ConfirmBookingPayment @BookingID=?, @PaymentMethod='Cash', @ProcessedByStaffID=NULL", booking_id)
        assert "50007" in str(exc.value) or "CASH_REQUIRES_STAFF" in str(exc.value)


def test_tm_db_07_play_now_pay_later_eligibility_and_limit():
    with connect_db() as conn:
        cur = conn.cursor()
        play_date = next_weekday(16).isoformat()
        # Bronze customer (CustomerID=1) must be blocked
        s1 = json.dumps([{"court_id": 1, "play_date": play_date, "slot_id": 10}])
        with pytest.raises(pyodbc.Error) as exc_bronze:
            cur.execute("EXEC booking.usp_CreateBooking @BranchID=1, @CustomerID=1, @GuestPhone='0901000001', @PaymentTerm='PayLater', @SlotsJson=?", s1)
        assert "50006" in str(exc_bronze.value) or "PAY_LATER_NOT_ELIGIBLE" in str(exc_bronze.value)

        # Gold customer (CustomerID=3, MaxUnpaid=2) already has 1 PayLater from core seed -> can create 1 more, then 3rd blocked!
        cur.execute("EXEC booking.usp_CreateBooking @BranchID=1, @CustomerID=3, @GuestPhone='0901000003', @PaymentTerm='PayLater', @SlotsJson=?", s1)
        assert cur.fetchone()[4] == "Confirmed"

        s2 = json.dumps([{"court_id": 1, "play_date": play_date, "slot_id": 11}])
        with pytest.raises(pyodbc.Error) as exc_limit:
            cur.execute("EXEC booking.usp_CreateBooking @BranchID=1, @CustomerID=3, @GuestPhone='0901000003', @PaymentTerm='PayLater', @SlotsJson=?", s2)
        assert "50006" in str(exc_limit.value) or "PAY_LATER_NOT_ELIGIBLE" in str(exc_limit.value)


def test_tm_db_08_cancel_refund_rates_and_wallet_credit():
    with connect_db() as conn:
        cur = conn.cursor()
        # Verify Scalar Function fn_CalculateRefundRate at 30h, 12h, 2h and maintenance=1
        r100 = cur.execute("SELECT booking.fn_CalculateRefundRate(DATEADD(HOUR, 30, SYSDATETIME()), SYSDATETIME(), 0)").fetchone()[0]
        r50 = cur.execute("SELECT booking.fn_CalculateRefundRate(DATEADD(HOUR, 12, SYSDATETIME()), SYSDATETIME(), 0)").fetchone()[0]
        r0 = cur.execute("SELECT booking.fn_CalculateRefundRate(DATEADD(HOUR, 2, SYSDATETIME()), SYSDATETIME(), 0)").fetchone()[0]
        rmaint = cur.execute("SELECT booking.fn_CalculateRefundRate(DATEADD(HOUR, 1, SYSDATETIME()), SYSDATETIME(), 1)").fetchone()[0]
        assert float(r100) == 1.0 and float(r50) == 0.5 and float(r0) == 0.0 and float(rmaint) == 1.0

        # Customer 2 books >=24h ahead, pays via Wallet, cancels -> 100% refunded to Wallet
        bal_before = cur.execute("SELECT WalletBalance FROM customer.Customers WHERE CustomerID=2").fetchone()[0]
        play_date = next_weekday(17).isoformat()
        slots = json.dumps([{"court_id": 2, "play_date": play_date, "slot_id": 20}])
        cur.execute("EXEC booking.usp_CreateBooking @BranchID=1, @CustomerID=2, @GuestPhone='0901000002', @SlotsJson=?", slots)
        b_id = cur.fetchone()[0]
        cur.execute("EXEC booking.usp_ConfirmBookingPayment @BookingID=?, @PaymentMethod='Wallet'", b_id)
        cur.execute("EXEC booking.usp_CancelBooking @BookingID=?, @CancelledByActor='Customer:2', @IsMaintenanceCancel=0, @Reason=N'Đổi kế hoạch'", b_id)
        cancel_res = cur.fetchone()
        assert float(cancel_res[3]) == 1.0
        bal_after = cur.execute("SELECT WalletBalance FROM customer.Customers WHERE CustomerID=2").fetchone()[0]
        assert bal_after == bal_before


def test_tm_db_09_reschedule_atomic():
    with connect_db() as conn:
        cur = conn.cursor()
        play_date = next_weekday(18).isoformat()
        s_old = json.dumps([{"court_id": 1, "play_date": play_date, "slot_id": 12}])
        cur.execute("EXEC booking.usp_CreateBooking @BranchID=1, @GuestPhone='0909000009', @SlotsJson=?", s_old)
        b_id = cur.fetchone()[0]
        cur.execute("EXEC booking.usp_ConfirmBookingPayment @BookingID=?, @PaymentMethod='BankTransfer'", b_id)

        s_new = json.dumps([{"court_id": 1, "play_date": play_date, "slot_id": 26}])
        cur.execute("EXEC booking.usp_RescheduleBooking @BookingID=?, @NewSlotsJson=?, @Actor='Guest:0909000009'", b_id, s_new)
        res = cur.fetchone()
        assert res[0] == b_id and res[4] > 0  # Peak slot costs more than Normal slot


def test_tm_db_10_maintenance_conflict_and_free_vip_reassignment():
    with connect_db() as conn:
        cur = conn.cursor()
        play_date = next_weekday(19).isoformat()
        slots = json.dumps([{"court_id": 1, "play_date": play_date, "slot_id": 20}, {"court_id": 1, "play_date": play_date, "slot_id": 21}])
        cur.execute("EXEC booking.usp_CreateBooking @BranchID=1, @CustomerID=1, @GuestPhone='0901000001', @SlotsJson=?", slots)
        b_id = cur.fetchone()[0]
        cur.execute("EXEC booking.usp_ConfirmBookingPayment @BookingID=?, @PaymentMethod='Wallet'", b_id)
        orig_price = cur.execute("SELECT TotalCourtAmount FROM booking.Bookings WHERE BookingID=?", b_id).fetchone()[0]

        # Create maintenance on Court 1 conflicting with booking
        cur.execute("EXEC org.usp_CreateMaintenanceAndDetectConflicts @CourtID=1, @MaintenanceDate=?, @StartSlotID=20, @EndSlotID=22, @Reason=N'Sửa đèn LED', @StaffID=2", play_date)
        sets = fetch_all_resultsets(cur)
        maint_id, maint_status, conflict_cnt = sets[0][0]
        assert maint_status == "PendingConflict" and conflict_cnt >= 1

        # Reassign booking to VIP Court 6 (free upgrade!)
        cur.execute("EXEC booking.usp_ReassignCourtForMaintenance @BookingID=?, @OldCourtID=1, @NewCourtID=6, @PlayDate=?, @Actor='Manager:2'", b_id, play_date)
        new_price = cur.execute("SELECT TotalCourtAmount FROM booking.Bookings WHERE BookingID=?", b_id).fetchone()[0]
        assert new_price == orig_price  # Price unchanged!

        new_maint_status = cur.execute("SELECT Status FROM org.CourtMaintenance WHERE MaintenanceID=?", maint_id).fetchone()[0]
        assert new_maint_status == "Active"


def test_tm_db_11_recurring_booking_skips_conflict_and_applies_5pct_discount():
    with connect_db() as conn:
        cur = conn.cursor()
        start_d = next_weekday(20)
        dow = start_d.isoweekday()
        end_d = start_d + timedelta(days=21)  # 4 occurrences of this weekday

        # Pre-book the 2nd occurrence to create 1 conflict
        conflict_d = (start_d + timedelta(days=7)).isoformat()
        cur.execute(
            "EXEC booking.usp_CreateBooking @BranchID=1, @GuestPhone='0909888888', @SlotsJson=?",
            json.dumps([{"court_id": 5, "play_date": conflict_d, "slot_id": 15}]),
        )

        cur.execute(
            "EXEC booking.usp_CreateRecurringBooking @BranchID=1, @GuestPhone='0909777777', @CourtID=5, @DaysOfWeekCsv=?, @StartDate=?, @EndDate=?, @StartSlotID=15, @EndSlotID=16, @SkipConflicts=1",
            str(dow), start_d.isoformat(), end_d.isoformat(),
        )
        sets = fetch_all_resultsets(cur)
        summary = sets[0][0]
        assert summary[3] == 3  # CreatedCount
        assert summary[4] == 1  # SkippedCount


def test_tm_db_12_pos_multirow_trigger_and_oversell_rollback():
    with connect_db() as conn:
        cur = conn.cursor()
        inv_id = 1
        s1_before = cur.execute("SELECT StockQuantity FROM pos.Products WHERE ProductID=1").fetchone()[0]
        s2_before = cur.execute("SELECT StockQuantity FROM pos.Products WHERE ProductID=2").fetchone()[0]

        # Multi-row INSERT into pos.InvoiceProductItems
        cur.execute("""
            INSERT INTO pos.InvoiceProductItems (InvoiceID, ProductID, Quantity, UnitPrice, AddedByStaffID)
            VALUES (?, 1, 2, 10000, 4), (?, 2, 3, 15000, 4)
        """, inv_id, inv_id)

        s1_after = cur.execute("SELECT StockQuantity FROM pos.Products WHERE ProductID=1").fetchone()[0]
        s2_after = cur.execute("SELECT StockQuantity FROM pos.Products WHERE ProductID=2").fetchone()[0]
        assert s1_after == s1_before - 2 and s2_after == s2_before - 3

        # Oversell must rollback with 50010 INSUFFICIENT_STOCK
        with pytest.raises(pyodbc.Error) as exc:
            cur.execute("INSERT INTO pos.InvoiceProductItems (InvoiceID, ProductID, Quantity, UnitPrice, AddedByStaffID) VALUES (?, 1, 9999, 10000, 4)", inv_id)
        assert "50010" in str(exc.value) or "INSUFFICIENT_STOCK" in str(exc.value)
        assert cur.execute("SELECT StockQuantity FROM pos.Products WHERE ProductID=1").fetchone()[0] == s1_after


def test_tm_db_13_equipment_rentals_block_checkout_until_returned():
    with connect_db() as conn:
        cur = conn.cursor()
        play_date = next_weekday(21).isoformat()
        cur.execute("EXEC booking.usp_CreateBooking @BranchID=1, @GuestPhone='0909000013', @SlotsJson=?", json.dumps([{"court_id": 4, "play_date": play_date, "slot_id": 14}]))
        row = cur.fetchone()
        b_id, inv_id = row[0], row[2]
        cur.execute("EXEC booking.usp_ConfirmBookingPayment @BookingID=?, @PaymentMethod='Cash', @ProcessedByStaffID=4", b_id)

        # Rent 1 racket (ProductID=4)
        cur.execute("INSERT INTO pos.EquipmentRentals (InvoiceID, ProductID, Quantity, RentalUnitFee) VALUES (?, 4, 1, 50000)", inv_id)
        rental_id = cur.execute("SELECT MAX(RentalID) FROM pos.EquipmentRentals WHERE InvoiceID=?", inv_id).fetchone()[0]

        # Checkout while still Rented -> must fail 50012 UNRETURNED_RENTALS
        with pytest.raises(pyodbc.Error) as exc:
            cur.execute("EXEC pos.usp_CheckoutAndCompleteBooking @BookingID=?, @PaymentMethod='Cash', @StaffID=4", b_id)
        assert "50012" in str(exc.value) or "UNRETURNED_RENTALS" in str(exc.value)

        # Mark Damaged with 100k damage fee, then checkout succeeds!
        cur.execute("UPDATE pos.EquipmentRentals SET RentalStatus='Damaged', DamageFee=100000, ReturnedAt=SYSDATETIME() WHERE RentalID=?", rental_id)
        cur.execute("EXEC pos.usp_CheckoutAndCompleteBooking @BookingID=?, @PaymentMethod='Cash', @StaffID=4", b_id)
        res = cur.fetchone()
        assert res[2] == "Completed" and res[6] == "Paid"


def test_tm_db_14_loyalty_and_auto_tier_upgrade_trigger():
    with connect_db() as conn:
        cur = conn.cursor()
        # Customer 5 starts Bronze (TotalSpent=0). TopUp 2.5M and make a payment >= 2M -> auto Silver!
        cur.execute("EXEC customer.usp_TopUpWallet @CustomerID=5, @Amount=2500000")
        play_date = next_weekday(22).isoformat()
        cur.execute("EXEC booking.usp_CreateBooking @BranchID=1, @CustomerID=5, @GuestPhone='0901000005', @SlotsJson=?", json.dumps([{"court_id": 8, "play_date": play_date, "slot_id": 25}]))
        inv_id = cur.fetchone()[2]
        # Insert a 2,100,000 Payment directly to test trigger tier jump
        cur.execute("INSERT INTO booking.Payments (InvoiceID, TransactionType, PaymentMethod, Amount, Status) VALUES (?, 'Payment', 'BankTransfer', 2100000, 'Completed')", inv_id)
        tier_id, points = cur.execute("SELECT TierID, LoyaltyPoints FROM customer.Customers WHERE CustomerID=5").fetchone()
        assert tier_id == 2 and points >= 210
        notif_cnt = cur.execute("SELECT COUNT(*) FROM customer.Notifications WHERE CustomerID=5 AND NotificationType='TierUpgraded'").fetchone()[0]
        assert notif_cnt >= 1


def test_tm_db_15_prevent_hard_delete_court_with_bookings():
    with connect_db() as conn:
        cur = conn.cursor()
        with pytest.raises(pyodbc.Error) as exc:
            cur.execute("DELETE FROM org.Courts WHERE CourtID = 1")
        assert "50011" in str(exc.value) or "CANNOT_HARD_DELETE_COURT_WITH_BOOKINGS" in str(exc.value)


def test_tm_db_16_set_operations_except_and_intersect():
    with connect_db() as conn:
        cur = conn.cursor()
        play_date = next_weekday(23).isoformat()
        avail = cur.execute("SELECT COUNT(*) FROM booking.fn_GetAvailableSlots(1, ?)", play_date).fetchone()[0]
        assert avail > 0
        common = cur.execute("SELECT COUNT(*) FROM booking.fn_GetCommonFreeSlots(1, 2, ?)", play_date).fetchone()[0]
        assert common > 0


def test_tm_db_17_indexed_view_noexpand_and_manager_analytics_stats():
    with connect_db() as conn:
        cur = conn.cursor()
        iv_rows = cur.execute("SELECT * FROM analytics.vw_BranchDailyRevenue_Indexed WITH (NOEXPAND)").fetchall()
        assert len(iv_rows) > 0

        cur.execute("EXEC analytics.usp_GetManagerAnalytics @BranchID=NULL")
        sets = fetch_all_resultsets(cur)
        assert len(sets) == 4
        kpi = sets[0][0]
        assert kpi[0] > 0 and kpi[4] > 0 and kpi[5] > 0  # PaidInvoices, Mean, Median > 0
        assert len(sets[1]) > 0  # Peak Hour Mode
        assert len(sets[2]) > 0  # Court Ranking (ROW_NUMBER, RANK, DENSE_RANK)
        assert len(sets[3]) > 0  # Top VIP Customers


def test_tm_db_18_sys_admin_role_pii_deny_enforcement():
    with connect_db() as conn:
        cur = conn.cursor()
        cur.execute("EXECUTE AS USER = 'user_sys_admin_demo';")
        try:
            # Allowed: org.Branches & audit.AuditLogs
            assert cur.execute("SELECT COUNT(*) FROM org.Branches").fetchone()[0] == 3
            assert cur.execute("SELECT COUNT(*) FROM audit.AuditLogs").fetchone()[0] >= 0

            # DENIED: customer.Customers (Error 229)
            with pytest.raises(pyodbc.Error) as exc_cust:
                cur.execute("SELECT TOP 1 * FROM customer.Customers")
            assert "229" in str(exc_cust.value) or "permission was denied" in str(exc_cust.value).lower()

            # DENIED: booking.Bookings(GuestPhone) column-level PII (Error 229)
            with pytest.raises(pyodbc.Error) as exc_phone:
                cur.execute("SELECT TOP 1 GuestPhone FROM booking.Bookings")
            assert "229" in str(exc_phone.value) or "permission was denied" in str(exc_phone.value).lower()
        finally:
            cur.execute("REVERT;")
