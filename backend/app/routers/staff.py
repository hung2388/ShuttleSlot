from __future__ import annotations

import json
from datetime import date
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from backend.app.core.errors import raise_from_sql_error
from backend.app.core.security import require_roles
from backend.app.db.session import exec_sp_resultsets, execute_write, query_all, query_one

router = APIRouter(prefix="/api/staff", tags=["Staff POS & Counter"])


class WalkInSlot(BaseModel):
    court_id: int
    play_date: date
    slot_id: int


class WalkInBookingRequest(BaseModel):
    branch_id: int | None = None
    guest_name: str | None = Field(default="Khách vãng lai")
    guest_phone: str = Field(..., min_length=9, max_length=15)
    payment_method: str = Field(default="Cash", pattern="^(Cash|BankTransfer)$")
    slots: list[WalkInSlot] = Field(..., min_length=1)


class AddPosItemRequest(BaseModel):
    product_id: int
    quantity: int = Field(..., gt=0)


class AddRentalRequest(BaseModel):
    product_id: int
    quantity: int = Field(..., gt=0)


class ReturnRentalRequest(BaseModel):
    rental_status: str = Field(..., pattern="^(Returned|Damaged)$")
    damage_fee: int = Field(default=0, ge=0)


class CheckoutRequest(BaseModel):
    payment_method: str = Field(default="Cash", pattern="^(Cash|BankTransfer|Wallet)$")


class StaffTopUpRequest(BaseModel):
    amount: int = Field(..., gt=0, le=50000000)
    note: str = Field(default="Nạp ví tại quầy lễ tân")


@router.get("/live-board")
def staff_live_board(
    play_date: date | None = Query(default=None),
    search: str | None = Query(default=None),
    branch_id: int | None = Query(default=None),
    user: dict[str, Any] = Depends(require_roles("Staff", "Manager")),
):
    exec_sp_resultsets("EXEC booking.usp_ExpireUnpaidBookings @ReturnResult = 0")
    effective_branch = user.get("branch_id") if user["role"] == "Staff" else (branch_id or user.get("branch_id"))
    target_date = play_date or date.today()
    like_q = f"%{search.strip()}%" if search and search.strip() else None

    bookings = query_all(
        """
        SELECT DISTINCT
            b.BookingID, b.BookingCode, b.BranchID, b.CustomerID, b.GuestName, b.GuestPhone,
            b.BookingChannel, b.PaymentTerm, b.Status, b.TotalCourtAmount, b.NeedsReassignment, b.CreatedAt,
            i.InvoiceID, i.InvoiceCode, i.CourtSubtotal, i.PosSubtotal, i.RentalSubtotal,
            i.TotalDiscount, i.FinalAmount, i.PaidAmount, i.PaymentStatus
        FROM booking.Bookings AS b
        INNER JOIN booking.Invoices AS i ON i.BookingID = b.BookingID
        LEFT JOIN booking.BookingSlots AS bs ON bs.BookingID = b.BookingID
        WHERE (:bid IS NULL OR b.BranchID = :bid)
          AND (
              (:q IS NOT NULL AND (b.GuestPhone LIKE :q OR b.BookingCode LIKE :q OR b.GuestName LIKE :q))
              OR (:q IS NULL AND (bs.PlayDate = :pd OR CAST(b.CreatedAt AS DATE) = :pd))
          )
        ORDER BY b.CreatedAt DESC
        """,
        {"bid": effective_branch, "pd": target_date, "q": like_q},
    )
    return {"branch_id": effective_branch, "play_date": target_date.isoformat(), "bookings": bookings}


@router.post("/walkin-booking", status_code=201)
def create_walkin_booking(body: WalkInBookingRequest, user: dict[str, Any] = Depends(require_roles("Staff", "Manager"))):
    effective_branch = user.get("branch_id") or body.branch_id or 1
    slots_json = json.dumps([
        {"court_id": s.court_id, "play_date": s.play_date.isoformat(), "slot_id": s.slot_id}
        for s in body.slots
    ])
    try:
        create_sets = exec_sp_resultsets(
            """
            EXEC booking.usp_CreateBooking
                @BranchID = ?, @CustomerID = NULL, @GuestName = ?, @GuestPhone = ?,
                @BookingChannel = 'WalkIn', @PaymentTerm = 'Prepaid', @VoucherCode = NULL,
                @SlotsJson = ?, @Note = N'Đặt vãng lai tại quầy', @CreatedByStaffID = ?
            """,
            (effective_branch, body.guest_name, body.guest_phone.strip(), slots_json, user["staff_id"]),
        )
        bk = create_sets[0][0]
        pay_sets = exec_sp_resultsets(
            "EXEC booking.usp_ConfirmBookingPayment @BookingID = ?, @PaymentMethod = ?, @ProcessedByStaffID = ?",
            (bk["BookingID"], body.payment_method, user["staff_id"]),
        )
        return {"booking": bk, "payment": pay_sets[0][0]}
    except Exception as exc:
        raise_from_sql_error(exc)


@router.post("/bookings/{booking_id}/checkin")
def checkin_booking(booking_id: int, user: dict[str, Any] = Depends(require_roles("Staff", "Manager"))):
    bk = query_one("SELECT BookingID, Status FROM booking.Bookings WHERE BookingID = :bid", {"bid": booking_id})
    if not bk:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy đơn đặt sân."})
    if bk["Status"] != "Confirmed":
        raise HTTPException(status_code=400, detail={"error_code": "INVALID_STATUS", "message": "Chỉ đơn Confirmed mới có thể Check-in."})
    execute_write("UPDATE booking.Bookings SET Status = 'CheckedIn', UpdatedAt = SYSDATETIME() WHERE BookingID = :bid", {"bid": booking_id})
    return {"booking_id": booking_id, "status": "CheckedIn"}


@router.get("/products")
def list_branch_products(branch_id: int | None = Query(default=None), user: dict[str, Any] = Depends(require_roles("Staff", "Manager"))):
    effective_branch = user.get("branch_id") if user["role"] == "Staff" else (branch_id or user.get("branch_id"))
    rows = query_all(
        """
        SELECT ProductID, BranchID, SKU, ProductName, Category, ItemKind, UnitPrice, StockQuantity, ReorderLevel, IsActive
        FROM pos.Products
        WHERE IsDeleted = 0 AND IsActive = 1 AND (:bid IS NULL OR BranchID = :bid)
        ORDER BY ItemKind, ProductName
        """,
        {"bid": effective_branch},
    )
    return {"products": rows}


@router.post("/invoices/{invoice_id}/items", status_code=201)
def add_pos_item(invoice_id: int, body: AddPosItemRequest, user: dict[str, Any] = Depends(require_roles("Staff", "Manager"))):
    prod = query_one("SELECT ProductID, UnitPrice, ItemKind FROM pos.Products WHERE ProductID = :pid AND IsDeleted = 0", {"pid": body.product_id})
    if not prod or prod["ItemKind"] != "Consumable":
        raise HTTPException(status_code=400, detail={"error_code": "INVALID_PRODUCT", "message": "Sản phẩm bán hàng không hợp lệ."})
    try:
        execute_write(
            """
            INSERT INTO pos.InvoiceProductItems (InvoiceID, ProductID, Quantity, UnitPrice, AddedByStaffID)
            VALUES (:iid, :pid, :qty, :price, :sid)
            """,
            {"iid": invoice_id, "pid": body.product_id, "qty": body.quantity, "price": prod["UnitPrice"], "sid": user["staff_id"]},
        )
        return {"message": "Đã thêm sản phẩm vào hóa đơn (Trigger đã tự động trừ tồn kho)."}
    except Exception as exc:
        raise_from_sql_error(exc)


@router.post("/invoices/{invoice_id}/rentals", status_code=201)
def add_equipment_rental(invoice_id: int, body: AddRentalRequest, user: dict[str, Any] = Depends(require_roles("Staff", "Manager"))):
    prod = query_one("SELECT ProductID, UnitPrice, ItemKind FROM pos.Products WHERE ProductID = :pid AND IsDeleted = 0", {"pid": body.product_id})
    if not prod or prod["ItemKind"] != "Rental":
        raise HTTPException(status_code=400, detail={"error_code": "INVALID_RENTAL", "message": "Dụng cụ cho thuê không hợp lệ."})
    try:
        execute_write(
            """
            INSERT INTO pos.EquipmentRentals (InvoiceID, ProductID, Quantity, RentalUnitFee)
            VALUES (:iid, :pid, :qty, :fee)
            """,
            {"iid": invoice_id, "pid": body.product_id, "qty": body.quantity, "fee": prod["UnitPrice"]},
        )
        rental = query_one("SELECT TOP 1 * FROM pos.EquipmentRentals WHERE InvoiceID = :iid ORDER BY RentalID DESC", {"iid": invoice_id})
        return {"rental": rental}
    except Exception as exc:
        raise_from_sql_error(exc)


@router.patch("/rentals/{rental_id}/return")
def return_equipment_rental(rental_id: int, body: ReturnRentalRequest, user: dict[str, Any] = Depends(require_roles("Staff", "Manager"))):
    try:
        updated = execute_write(
            """
            UPDATE pos.EquipmentRentals
            SET RentalStatus = :st, DamageFee = :df, ReturnedAt = SYSDATETIME()
            WHERE RentalID = :rid AND RentalStatus = 'Rented'
            """,
            {"st": body.rental_status, "df": body.damage_fee, "rid": rental_id},
        )
        if updated == 0:
            raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy lượt thuê đang mở."})
        return {"rental_id": rental_id, "rental_status": body.rental_status, "damage_fee": body.damage_fee}
    except HTTPException:
        raise
    except Exception as exc:
        raise_from_sql_error(exc)


@router.post("/bookings/{booking_id}/checkout")
def checkout_booking(booking_id: int, body: CheckoutRequest, user: dict[str, Any] = Depends(require_roles("Staff", "Manager"))):
    try:
        sets = exec_sp_resultsets(
            "EXEC pos.usp_CheckoutAndCompleteBooking @BookingID = ?, @PaymentMethod = ?, @StaffID = ?",
            (booking_id, body.payment_method, user["staff_id"]),
        )
        return {"result": sets[0][0]}
    except Exception as exc:
        raise_from_sql_error(exc)


@router.post("/customers/{customer_id}/topup")
def staff_topup_customer(customer_id: int, body: StaffTopUpRequest, user: dict[str, Any] = Depends(require_roles("Staff", "Manager"))):
    try:
        sets = exec_sp_resultsets(
            "EXEC customer.usp_TopUpWallet @CustomerID = ?, @Amount = ?, @StaffID = ?, @Note = ?",
            (customer_id, body.amount, user["staff_id"], body.note),
        )
        return {"result": sets[0][0]}
    except Exception as exc:
        raise_from_sql_error(exc)
