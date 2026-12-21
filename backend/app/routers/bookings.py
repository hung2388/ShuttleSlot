from __future__ import annotations

import json
from datetime import date
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from backend.app.core.errors import raise_from_sql_error
from backend.app.core.security import get_optional_user
from backend.app.db.session import exec_sp_resultsets, query_all, query_one

router = APIRouter(prefix="/api", tags=["Bookings & Recurring"])


class SlotItem(BaseModel):
    court_id: int
    play_date: date
    slot_id: int


class CreateBookingRequest(BaseModel):
    branch_id: int
    guest_name: str | None = Field(default=None, max_length=100)
    guest_phone: str = Field(..., min_length=9, max_length=15)
    payment_term: str = Field(default="Prepaid", pattern="^(Prepaid|PayLater)$")
    voucher_code: str | None = None
    note: str | None = None
    slots: list[SlotItem] = Field(..., min_length=1)


class ConfirmPaymentRequest(BaseModel):
    payment_method: str = Field(..., pattern="^(BankTransfer|Wallet|Cash)$")
    transaction_ref: str | None = None


class CancelBookingRequest(BaseModel):
    reason: str | None = Field(default="Khách hàng yêu cầu hủy")
    phone: str | None = None
    is_maintenance_cancel: bool = False


class RescheduleRequest(BaseModel):
    new_slots: list[SlotItem] = Field(..., min_length=1)
    phone: str | None = None


class ReassignCourtRequest(BaseModel):
    old_court_id: int
    new_court_id: int
    play_date: date


class RecurringRequest(BaseModel):
    branch_id: int
    court_id: int
    guest_name: str | None = None
    guest_phone: str = Field(..., min_length=9, max_length=15)
    days_of_week_csv: str = Field(..., min_length=1, max_length=20)  # e.g. "2,4,6"
    start_date: date
    end_date: date
    start_slot_id: int
    end_slot_id: int
    payment_term: str = Field(default="Prepaid", pattern="^(Prepaid|PayLater)$")
    skip_conflicts: bool = True


class QuoteRequest(BaseModel):
    branch_id: int
    guest_phone: str | None = None
    voucher_code: str | None = None
    slots: list[SlotItem] = Field(..., min_length=1)


@router.post("/bookings/quote")
def quote_booking(body: QuoteRequest, user: dict[str, Any] | None = Depends(get_optional_user)):
    """Live price preview for Step 2 Checkout: computes base slot prices, member discount, and validates voucher without writing to DB."""
    customer_id = user["customer_id"] if user and user.get("role") == "Customer" else None
    slot_details = []
    court_subtotal = 0

    for s in body.slots:
        info = query_one(
            """
            SELECT c.CourtID, c.CourtCode, c.CourtName, c.CourtType,
                   ts.SlotID, ts.StartTime, ts.EndTime, ts.TimeBand,
                   org.fn_GetSlotUnitPrice(:bid, c.CourtType, :pd, ts.SlotID) AS UnitPrice
            FROM org.Courts AS c
            INNER JOIN org.TimeSlots AS ts ON ts.SlotID = :sid
            WHERE c.CourtID = :cid AND c.BranchID = :bid AND c.IsDeleted = 0
            """,
            {"bid": body.branch_id, "cid": s.court_id, "pd": s.play_date, "sid": s.slot_id},
        )
        if not info:
            raise HTTPException(status_code=400, detail={"error_code": "INVALID_SLOT", "message": f"Sân #{s.court_id} hoặc khung giờ #{s.slot_id} không hợp lệ."})
        price = int(info["UnitPrice"] or 0)
        court_subtotal += price
        slot_details.append({**info, "PlayDate": s.play_date.isoformat(), "UnitPrice": price})

    member_discount_pct = 0.0
    tier_name = "Guest"
    allow_pay_later = False
    wallet_balance = 0
    if customer_id:
        cu = query_one(
            """
            SELECT mt.TierName, mt.DiscountPercent, mt.AllowPayLater, c.WalletBalance
            FROM customer.Customers AS c
            INNER JOIN customer.MembershipTiers AS mt ON mt.TierID = c.TierID
            WHERE c.CustomerID = :cid
            """,
            {"cid": customer_id},
        )
        if cu:
            tier_name = cu["TierName"]
            member_discount_pct = float(cu["DiscountPercent"])
            allow_pay_later = bool(cu["AllowPayLater"])
            wallet_balance = int(cu["WalletBalance"])

    member_discount = int(court_subtotal * member_discount_pct // 100)
    voucher_discount = 0
    voucher_message = None

    if body.voucher_code and body.voucher_code.strip():
        vcode = body.voucher_code.strip().upper()
        v = query_one(
            """
            SELECT VoucherID, VoucherCode, Description, DiscountType, DiscountValue,
                   MaxDiscountAmount, MinOrderAmount, MaxUsage, UsedCount, UsagePerUser
            FROM booking.Vouchers
            WHERE VoucherCode = :vc AND IsActive = 1 AND SYSDATETIME() BETWEEN ValidFrom AND ValidTo
            """,
            {"vc": vcode},
        )
        if not v:
            raise HTTPException(status_code=400, detail={"error_code": "INVALID_VOUCHER", "message": f"Mã giảm giá '{vcode}' không tồn tại hoặc đã hết hạn."})
        if v["UsedCount"] >= v["MaxUsage"]:
            raise HTTPException(status_code=400, detail={"error_code": "INVALID_VOUCHER", "message": f"Mã '{vcode}' đã hết lượt sử dụng."})
        if court_subtotal < v["MinOrderAmount"]:
            raise HTTPException(status_code=400, detail={"error_code": "INVALID_VOUCHER", "message": f"Đơn tối thiểu {int(v['MinOrderAmount']):,}đ mới áp dụng được mã '{vcode}'."})

        if v["DiscountType"] == "Percent":
            voucher_discount = int(court_subtotal * float(v["DiscountValue"]) // 100)
            if v["MaxDiscountAmount"] is not None and voucher_discount > int(v["MaxDiscountAmount"]):
                voucher_discount = int(v["MaxDiscountAmount"])
        else:
            voucher_discount = int(v["DiscountValue"])
        voucher_message = v["Description"] or f"Đã áp dụng mã {vcode}"

    final_amount = max(0, court_subtotal - member_discount - voucher_discount)
    return {
        "slot_details": slot_details,
        "court_subtotal": court_subtotal,
        "tier_name": tier_name,
        "member_discount_percent": member_discount_pct,
        "member_discount": member_discount,
        "voucher_code": body.voucher_code.strip().upper() if body.voucher_code else None,
        "voucher_discount": voucher_discount,
        "voucher_message": voucher_message,
        "final_amount": final_amount,
        "allow_pay_later": allow_pay_later,
        "wallet_balance": wallet_balance,
    }


@router.get("/bookings/{booking_id}/cancel-preview")
def get_cancel_preview(booking_id: int):
    """Returns exact cancellation policy, hours remaining, and expected refund for the dedicated Cancel Modal."""
    row = query_one(
        """
        SELECT
            b.BookingID, b.BookingCode, b.Status, b.CustomerID, b.GuestName, b.GuestPhone,
            br.BranchName, i.FinalAmount, i.PaidAmount, i.PaymentStatus,
            MIN(DATEADD(SECOND, DATEDIFF(SECOND, CAST('00:00:00' AS TIME(0)), ts.StartTime), CAST(bs.PlayDate AS DATETIME2(0)))) AS EarliestPlayTime,
            DATEDIFF(HOUR, SYSDATETIME(), MIN(DATEADD(SECOND, DATEDIFF(SECOND, CAST('00:00:00' AS TIME(0)), ts.StartTime), CAST(bs.PlayDate AS DATETIME2(0))))) AS HoursRemaining,
            booking.fn_CalculateRefundRate(
                MIN(DATEADD(SECOND, DATEDIFF(SECOND, CAST('00:00:00' AS TIME(0)), ts.StartTime), CAST(bs.PlayDate AS DATETIME2(0)))),
                SYSDATETIME(),
                0
            ) AS RefundRate
        FROM booking.Bookings AS b
        INNER JOIN org.Branches AS br ON br.BranchID = b.BranchID
        INNER JOIN booking.Invoices AS i ON i.BookingID = b.BookingID
        LEFT JOIN booking.BookingSlots AS bs ON bs.BookingID = b.BookingID AND bs.SlotStatus IN ('Held', 'Booked')
        LEFT JOIN org.TimeSlots AS ts ON ts.SlotID = bs.SlotID
        WHERE b.BookingID = :bid
        GROUP BY b.BookingID, b.BookingCode, b.Status, b.CustomerID, b.GuestName, b.GuestPhone,
                 br.BranchName, i.FinalAmount, i.PaidAmount, i.PaymentStatus
        """,
        {"bid": booking_id},
    )
    if not row:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy đơn đặt sân."})

    refund_rate = float(row["RefundRate"] or 0)
    paid = int(row["PaidAmount"] or 0)
    expected_refund = int(paid * refund_rate)
    refund_channel = "Hoàn tự động vào Ví nội bộ ShuttleSlot" if row["CustomerID"] else "Chờ lễ tân chuyển khoản ngân hàng (PendingBankTransfer)"
    slots = query_all(
        """
        SELECT c.CourtCode, c.CourtName, bs.PlayDate, ts.StartTime, ts.EndTime, bs.UnitPrice
        FROM booking.BookingSlots AS bs
        INNER JOIN org.Courts AS c ON c.CourtID = bs.CourtID
        INNER JOIN org.TimeSlots AS ts ON ts.SlotID = bs.SlotID
        WHERE bs.BookingID = :bid AND bs.SlotStatus IN ('Held', 'Booked')
        ORDER BY bs.PlayDate, ts.SlotID
        """,
        {"bid": booking_id},
    )
    return {
        "preview": {
            **row,
            "RefundRatePercent": int(refund_rate * 100),
            "ExpectedRefundAmount": expected_refund,
            "RefundChannel": refund_channel,
        },
        "slots": slots,
    }


@router.post("/bookings", status_code=201)
def create_booking(body: CreateBookingRequest, user: dict[str, Any] | None = Depends(get_optional_user)):
    customer_id = user["customer_id"] if user and user.get("role") == "Customer" else None
    slots_json = json.dumps([
        {"court_id": s.court_id, "play_date": s.play_date.isoformat(), "slot_id": s.slot_id}
        for s in body.slots
    ])
    try:
        sets = exec_sp_resultsets(
            """
            EXEC booking.usp_CreateBooking
                @BranchID = ?, @CustomerID = ?, @GuestName = ?, @GuestPhone = ?,
                @BookingChannel = 'Online', @PaymentTerm = ?, @VoucherCode = ?,
                @SlotsJson = ?, @Note = ?
            """,
            (
                body.branch_id,
                customer_id,
                body.guest_name,
                body.guest_phone.strip(),
                body.payment_term,
                body.voucher_code.strip() if body.voucher_code else None,
                slots_json,
                body.note,
            ),
        )
        return {"booking": sets[0][0]}
    except Exception as exc:
        raise_from_sql_error(exc)


@router.post("/bookings/{booking_id}/confirm-payment")
def confirm_payment(booking_id: int, body: ConfirmPaymentRequest, user: dict[str, Any] | None = Depends(get_optional_user)):
    staff_id = user["staff_id"] if user and user.get("role") in ("Staff", "Manager") else None
    try:
        sets = exec_sp_resultsets(
            "EXEC booking.usp_ConfirmBookingPayment @BookingID = ?, @PaymentMethod = ?, @ProcessedByStaffID = ?, @TransactionRef = ?",
            (booking_id, body.payment_method, staff_id, body.transaction_ref),
        )
        return {"result": sets[0][0]}
    except Exception as exc:
        raise_from_sql_error(exc)


@router.get("/bookings/lookup")
def lookup_by_phone(phone: str = Query(..., min_length=9, max_length=15)):
    """Guest lookup strictly by Phone Number (uses IX_Bookings_GuestPhone)."""
    bookings = query_all(
        """
        SELECT
            b.BookingID, b.BookingCode, b.BranchID, br.BranchName,
            b.GuestName, b.GuestPhone, b.Status, b.PaymentTerm,
            b.HoldExpiresAt, b.TotalCourtAmount, b.NeedsReassignment, b.CreatedAt,
            i.InvoiceID, i.InvoiceCode, i.FinalAmount, i.PaidAmount, i.PaymentStatus,
            (SELECT MIN(PlayDate) FROM booking.BookingSlots bs WHERE bs.BookingID = b.BookingID) AS PlayDate,
            (SELECT COUNT(*) FROM booking.BookingSlots bs WHERE bs.BookingID = b.BookingID AND bs.SlotStatus <> 'Released') AS ActiveSlotCount
        FROM booking.Bookings AS b
        INNER JOIN org.Branches AS br ON br.BranchID = b.BranchID
        LEFT JOIN booking.Invoices AS i ON i.BookingID = b.BookingID
        WHERE b.GuestPhone = :phone
        ORDER BY b.CreatedAt DESC
        """,
        {"phone": phone.strip()},
    )
    return {"phone": phone.strip(), "bookings": bookings}


@router.get("/bookings/{booking_id}")
def get_booking_detail(booking_id: int):
    booking = query_one(
        """
        SELECT
            b.*, br.BranchName, br.Address AS BranchAddress, br.Phone AS BranchPhone,
            i.InvoiceID, i.InvoiceCode, i.CourtSubtotal, i.PosSubtotal, i.RentalSubtotal,
            i.MemberDiscount, i.VoucherDiscount, i.RecurringDiscount, i.TotalDiscount,
            i.FinalAmount, i.PaidAmount, i.PaymentStatus,
            v.VoucherCode
        FROM booking.Bookings AS b
        INNER JOIN org.Branches AS br ON br.BranchID = b.BranchID
        LEFT JOIN booking.Invoices AS i ON i.BookingID = b.BookingID
        LEFT JOIN booking.VoucherUsages AS vu ON vu.BookingID = b.BookingID
        LEFT JOIN booking.Vouchers AS v ON v.VoucherID = vu.VoucherID
        WHERE b.BookingID = :bid
        """,
        {"bid": booking_id},
    )
    if not booking:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy đơn đặt sân."})

    slots = query_all(
        """
        SELECT bs.BookingSlotID, bs.CourtID, c.CourtCode, c.CourtName, c.CourtType,
               bs.PlayDate, bs.SlotID, ts.StartTime, ts.EndTime, bs.UnitPrice, bs.SlotStatus
        FROM booking.BookingSlots AS bs
        INNER JOIN org.Courts AS c ON c.CourtID = bs.CourtID
        INNER JOIN org.TimeSlots AS ts ON ts.SlotID = bs.SlotID
        WHERE bs.BookingID = :bid
        ORDER BY bs.PlayDate, bs.CourtID, bs.SlotID
        """,
        {"bid": booking_id},
    )
    pos_items = query_all(
        """
        SELECT pi.InvoiceItemID, pi.ProductID, p.ProductName, pi.Quantity, pi.UnitPrice, pi.LineTotal
        FROM pos.InvoiceProductItems AS pi
        INNER JOIN pos.Products AS p ON p.ProductID = pi.ProductID
        WHERE pi.InvoiceID = :iid
        """,
        {"iid": booking["InvoiceID"]},
    ) if booking["InvoiceID"] else []

    rentals = query_all(
        """
        SELECT er.RentalID, er.ProductID, p.ProductName, er.Quantity, er.RentalUnitFee, er.DamageFee, er.TotalRentalFee, er.RentalStatus
        FROM pos.EquipmentRentals AS er
        INNER JOIN pos.Products AS p ON p.ProductID = er.ProductID
        WHERE er.InvoiceID = :iid
        """,
        {"iid": booking["InvoiceID"]},
    ) if booking["InvoiceID"] else []

    payments = query_all(
        """
        SELECT p.PaymentID, p.TransactionType, p.PaymentMethod, p.Amount, p.Status, p.PaidAt
        FROM booking.Payments AS p
        WHERE p.InvoiceID = :iid
        ORDER BY p.PaidAt ASC, p.PaymentID ASC
        """,
        {"iid": booking["InvoiceID"]},
    ) if booking["InvoiceID"] else []

    return {"booking": booking, "slots": slots, "pos_items": pos_items, "rentals": rentals, "payments": payments}


@router.post("/bookings/{booking_id}/cancel")
def cancel_booking(booking_id: int, body: CancelBookingRequest, user: dict[str, Any] | None = Depends(get_optional_user)):
    actor = f"{user['role']}:{user.get('sub')}" if user else f"Guest:{body.phone or 'unknown'}"
    is_maint = 1 if (body.is_maintenance_cancel and user and user.get("role") in ("Staff", "Manager")) else 0
    try:
        sets = exec_sp_resultsets(
            "EXEC booking.usp_CancelBooking @BookingID = ?, @CancelledByActor = ?, @IsMaintenanceCancel = ?, @Reason = ?",
            (booking_id, actor, is_maint, body.reason),
        )
        return {"result": sets[0][0]}
    except Exception as exc:
        raise_from_sql_error(exc)


@router.post("/bookings/{booking_id}/reschedule")
def reschedule_booking(booking_id: int, body: RescheduleRequest, user: dict[str, Any] | None = Depends(get_optional_user)):
    is_staff = 1 if user and user.get("role") in ("Staff", "Manager") else 0
    actor = f"{user['role']}:{user.get('sub')}" if user else f"Guest:{body.phone or 'unknown'}"
    new_slots_json = json.dumps([
        {"court_id": s.court_id, "play_date": s.play_date.isoformat(), "slot_id": s.slot_id}
        for s in body.new_slots
    ])
    try:
        sets = exec_sp_resultsets(
            "EXEC booking.usp_RescheduleBooking @BookingID = ?, @NewSlotsJson = ?, @Actor = ?, @IsStaff = ?",
            (booking_id, new_slots_json, actor, is_staff),
        )
        return {"result": sets[0][0]}
    except Exception as exc:
        raise_from_sql_error(exc)


@router.post("/bookings/{booking_id}/accept-reassignment")
def accept_reassignment(booking_id: int, body: ReassignCourtRequest, user: dict[str, Any] | None = Depends(get_optional_user)):
    actor = f"{user['role']}:{user.get('sub')}" if user else "Guest"
    try:
        sets = exec_sp_resultsets(
            "EXEC booking.usp_ReassignCourtForMaintenance @BookingID = ?, @OldCourtID = ?, @NewCourtID = ?, @PlayDate = ?, @Actor = ?",
            (booking_id, body.old_court_id, body.new_court_id, body.play_date.isoformat(), actor),
        )
        return {"result": sets[0][0]}
    except Exception as exc:
        raise_from_sql_error(exc)


@router.post("/recurring/preview")
def preview_recurring(body: RecurringRequest):
    dates = query_all(
        """
        SELECT
            d.PlayDate,
            d.IsoDayOfWeek,
            CASE
                WHEN EXISTS (
                    SELECT 1 FROM booking.BookingSlots bs
                    WHERE bs.CourtID = :cid AND bs.PlayDate = d.PlayDate
                      AND bs.SlotID BETWEEN :s1 AND :s2 AND bs.SlotStatus IN ('Held','Booked')
                ) OR EXISTS (
                    SELECT 1 FROM org.CourtMaintenance cm
                    WHERE cm.CourtID = :cid AND cm.MaintenanceDate = d.PlayDate AND cm.Status = 'Active'
                      AND NOT (cm.EndSlotID < :s1 OR cm.StartSlotID > :s2)
                ) THEN 'Conflict'
                ELSE 'Available'
            END AS Status
        FROM booking.fn_ExpandRecurringDates(:sd, :ed, :csv) AS d
        ORDER BY d.PlayDate
        """,
        {
            "cid": body.court_id,
            "s1": body.start_slot_id,
            "s2": body.end_slot_id,
            "sd": body.start_date,
            "ed": body.end_date,
            "csv": body.days_of_week_csv,
        },
    )
    return {
        "total_dates": len(dates),
        "available_count": sum(1 for d in dates if d["Status"] == "Available"),
        "conflict_count": sum(1 for d in dates if d["Status"] == "Conflict"),
        "discount_percent": 5,
        "dates": dates,
    }


@router.post("/recurring", status_code=201)
def create_recurring(body: RecurringRequest, user: dict[str, Any] | None = Depends(get_optional_user)):
    customer_id = user["customer_id"] if user and user.get("role") == "Customer" else None
    try:
        sets = exec_sp_resultsets(
            """
            EXEC booking.usp_CreateRecurringBooking
                @BranchID = ?, @CustomerID = ?, @GuestName = ?, @GuestPhone = ?,
                @CourtID = ?, @DaysOfWeekCsv = ?, @StartDate = ?, @EndDate = ?,
                @StartSlotID = ?, @EndSlotID = ?, @PaymentTerm = ?, @SkipConflicts = ?
            """,
            (
                body.branch_id, customer_id, body.guest_name, body.guest_phone.strip(),
                body.court_id, body.days_of_week_csv, body.start_date.isoformat(),
                body.end_date.isoformat(), body.start_slot_id, body.end_slot_id,
                body.payment_term, 1 if body.skip_conflicts else 0,
            ),
        )
        return {"summary": sets[0][0], "details": sets[1] if len(sets) > 1 else []}
    except Exception as exc:
        raise_from_sql_error(exc)
