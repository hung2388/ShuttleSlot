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
            b.*, br.BranchName, br.Address AS BranchAddress,
            i.InvoiceID, i.InvoiceCode, i.CourtSubtotal, i.PosSubtotal, i.RentalSubtotal,
            i.MemberDiscount, i.VoucherDiscount, i.RecurringDiscount, i.TotalDiscount,
            i.FinalAmount, i.PaidAmount, i.PaymentStatus
        FROM booking.Bookings AS b
        INNER JOIN org.Branches AS br ON br.BranchID = b.BranchID
        LEFT JOIN booking.Invoices AS i ON i.BookingID = b.BookingID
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

    return {"booking": booking, "slots": slots, "pos_items": pos_items, "rentals": rentals}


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
