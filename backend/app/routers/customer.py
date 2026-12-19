from __future__ import annotations

from typing import Any
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from backend.app.core.errors import raise_from_sql_error
from backend.app.core.security import hash_password, require_roles
from backend.app.db.session import exec_sp_resultsets, execute_write, query_all, query_one

router = APIRouter(prefix="/api/me", tags=["Customer"])


class UpdateProfileRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=100)
    email: str | None = Field(default=None, max_length=150)
    new_password: str | None = Field(default=None, min_length=6, max_length=100)


class TopUpRequest(BaseModel):
    amount: int = Field(..., gt=0, le=50000000)
    note: str = Field(default="Nạp tiền ví ShuttleSlot (Mô phỏng)")


class CreateReviewRequest(BaseModel):
    booking_id: int
    rating: int = Field(..., ge=1, le=5)
    comment: str | None = Field(default=None, max_length=1000)


@router.get("/profile")
def get_profile(user: dict[str, Any] = Depends(require_roles("Customer"))):
    profile = query_one(
        """
        SELECT
            c.CustomerID, c.FullName, c.Phone, c.Email, c.TotalSpent, c.LoyaltyPoints, c.WalletBalance, c.CreatedAt,
            mt.TierID, mt.TierName, mt.DiscountPercent, mt.AllowPayLater, mt.MaxUnpaidBookings
        FROM customer.Customers AS c
        INNER JOIN customer.MembershipTiers AS mt ON mt.TierID = c.TierID
        WHERE c.CustomerID = :cid
        """,
        {"cid": user["customer_id"]},
    )
    next_tier = query_one(
        """
        SELECT TOP (1) TierName, MinTotalSpent, DiscountPercent
        FROM customer.MembershipTiers
        WHERE MinTotalSpent > :spent
        ORDER BY MinTotalSpent ASC
        """,
        {"spent": profile["TotalSpent"]},
    )
    return {"profile": profile, "next_tier": next_tier}


@router.patch("/profile")
def update_profile(body: UpdateProfileRequest, user: dict[str, Any] = Depends(require_roles("Customer"))):
    try:
        if body.full_name:
            execute_write("UPDATE customer.Customers SET FullName = :fn WHERE CustomerID = :cid", {"fn": body.full_name.strip(), "cid": user["customer_id"]})
        if body.email is not None:
            execute_write("UPDATE customer.Customers SET Email = :em WHERE CustomerID = :cid", {"em": body.email.strip() or None, "cid": user["customer_id"]})
        if body.new_password:
            execute_write("UPDATE customer.Customers SET PasswordHash = :ph WHERE CustomerID = :cid", {"ph": hash_password(body.new_password), "cid": user["customer_id"]})
    except Exception as exc:
        raise_from_sql_error(exc)
    return {"message": "Cập nhật hồ sơ thành công."}


@router.get("/bookings")
def get_my_bookings(user: dict[str, Any] = Depends(require_roles("Customer"))):
    rows = query_all(
        """
        SELECT
            b.BookingID, b.BookingCode, b.BranchID, br.BranchName,
            b.Status, b.PaymentTerm, b.HoldExpiresAt, b.TotalCourtAmount,
            b.NeedsReassignment, b.CreatedAt,
            i.InvoiceID, i.InvoiceCode, i.FinalAmount, i.PaidAmount, i.PaymentStatus,
            (SELECT MIN(PlayDate) FROM booking.BookingSlots bs WHERE bs.BookingID = b.BookingID) AS PlayDate,
            (SELECT COUNT(*) FROM booking.BookingSlots bs WHERE bs.BookingID = b.BookingID AND bs.SlotStatus <> 'Released') AS ActiveSlotCount,
            CASE WHEN EXISTS (SELECT 1 FROM customer.Reviews r WHERE r.BookingID = b.BookingID) THEN 1 ELSE 0 END AS HasReviewed
        FROM booking.Bookings AS b
        INNER JOIN org.Branches AS br ON br.BranchID = b.BranchID
        LEFT JOIN booking.Invoices AS i ON i.BookingID = b.BookingID
        WHERE b.CustomerID = :cid
        ORDER BY b.CreatedAt DESC
        """,
        {"cid": user["customer_id"]},
    )
    return {"bookings": rows}


@router.get("/wallet")
def get_wallet(user: dict[str, Any] = Depends(require_roles("Customer"))):
    bal = query_one("SELECT WalletBalance FROM customer.Customers WHERE CustomerID = :cid", {"cid": user["customer_id"]})
    txs = query_all(
        """
        SELECT TOP (50) WalletTxID, TransactionType, Amount, BalanceBefore, BalanceAfter, ReferenceCode, Note, CreatedAt
        FROM customer.WalletTransactions
        WHERE CustomerID = :cid
        ORDER BY CreatedAt DESC, WalletTxID DESC
        """,
        {"cid": user["customer_id"]},
    )
    return {"wallet_balance": bal["WalletBalance"], "transactions": txs}


@router.post("/wallet/topup")
def topup_wallet(body: TopUpRequest, user: dict[str, Any] = Depends(require_roles("Customer"))):
    try:
        sets = exec_sp_resultsets(
            "EXEC customer.usp_TopUpWallet @CustomerID = ?, @Amount = ?, @StaffID = NULL, @Note = ?",
            (user["customer_id"], body.amount, body.note),
        )
        return {"result": sets[0][0]}
    except Exception as exc:
        raise_from_sql_error(exc)


@router.post("/reviews", status_code=201)
def create_review(body: CreateReviewRequest, user: dict[str, Any] = Depends(require_roles("Customer"))):
    bk = query_one(
        """
        SELECT b.BookingID, b.BranchID, b.Status,
               (SELECT TOP 1 CourtID FROM booking.BookingSlots bs WHERE bs.BookingID = b.BookingID) AS CourtID
        FROM booking.Bookings AS b
        WHERE b.BookingID = :bid AND b.CustomerID = :cid
        """,
        {"bid": body.booking_id, "cid": user["customer_id"]},
    )
    if not bk or bk["Status"] != "Completed":
        raise HTTPException(status_code=400, detail={"error_code": "REVIEW_NOT_ALLOWED", "message": "Chỉ được đánh giá đơn đã hoàn tất (Completed)."})
    try:
        execute_write(
            """
            INSERT INTO customer.Reviews (BookingID, CustomerID, BranchID, CourtID, Rating, Comment)
            VALUES (:bid, :cid, :brid, :ctid, :rating, :comment)
            """,
            {
                "bid": body.booking_id,
                "cid": user["customer_id"],
                "brid": bk["BranchID"],
                "ctid": bk["CourtID"],
                "rating": body.rating,
                "comment": body.comment,
            },
        )
        return {"message": "Cảm ơn bạn đã đánh giá sân!"}
    except Exception as exc:
        raise_from_sql_error(exc)


@router.get("/notifications")
def list_notifications(user: dict[str, Any] = Depends(require_roles("Customer"))):
    rows = query_all(
        """
        SELECT TOP (30) NotificationID, Title, Message, NotificationType, RelatedBookingID, IsRead, CreatedAt
        FROM customer.Notifications
        WHERE CustomerID = :cid
        ORDER BY CreatedAt DESC
        """,
        {"cid": user["customer_id"]},
    )
    unread = sum(1 for r in rows if not r["IsRead"])
    return {"unread_count": unread, "notifications": rows}


@router.patch("/notifications/{notification_id}/read")
def mark_notification_read(notification_id: int, user: dict[str, Any] = Depends(require_roles("Customer"))):
    execute_write(
        "UPDATE customer.Notifications SET IsRead = 1 WHERE NotificationID = :nid AND CustomerID = :cid",
        {"nid": notification_id, "cid": user["customer_id"]},
    )
    return {"message": "Đã đánh dấu đã đọc."}
