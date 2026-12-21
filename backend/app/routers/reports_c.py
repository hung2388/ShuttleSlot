from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query

from backend.app.core.security import require_roles
from backend.app.db.session import query_all

router = APIRouter(prefix="/api/reports", tags=["Reports (Member C)"])


@router.get("/court-catalog")
def get_court_catalog_report(
    branch_id: int | None = Query(default=None, ge=1),
    court_type: str | None = Query(default=None, pattern="^(Standard|VIP|Competition)$"),
    has_ac: bool | None = Query(default=None),
):
    """Public read-only report backed by analytics.vw_BranchCourtCatalog."""
    rows = query_all(
        """
        SELECT
            BranchID, BranchCode, BranchName, City,
            CourtID, CourtCode, CourtName, CourtType, SurfaceType, Zone, HasAC, AmenitiesList
        FROM analytics.vw_BranchCourtCatalog
        WHERE (:bid IS NULL OR BranchID = :bid)
          AND (:ctype IS NULL OR CourtType = :ctype)
          AND (:has_ac IS NULL OR HasAC = :has_ac)
        ORDER BY BranchID, CourtID
        """,
        {
            "bid": branch_id,
            "ctype": court_type,
            "has_ac": None if has_ac is None else (1 if has_ac else 0),
        },
    )
    return {
        "view": "analytics.vw_BranchCourtCatalog",
        "count": len(rows),
        "items": rows,
    }


@router.get("/customer-booking-history")
def get_customer_booking_history_report(
    customer_id: int | None = Query(default=None, ge=1),
    booking_status: str | None = Query(
        default=None,
        pattern="^(PendingPayment|Confirmed|CheckedIn|Completed|Cancelled|Expired)$",
    ),
    payment_status: str | None = Query(
        default=None,
        pattern="^(Unpaid|PartiallyPaid|Paid|Refunded)$",
    ),
    top: int = Query(default=50, ge=1, le=500),
    user: dict[str, Any] = Depends(require_roles("Staff", "Manager")),
):
    """PII-protected report backed by analytics.vw_CustomerBookingHistory (denied to Admin)."""
    rows = query_all(
        """
        SELECT TOP (:top)
            CustomerID, FullName, TierName,
            BookingID, BookingCode, BranchName,
            BookingStatus, PaymentTerm, FinalAmount, PaymentStatus, CreatedAt
        FROM analytics.vw_CustomerBookingHistory
        WHERE (:cid IS NULL OR CustomerID = :cid)
          AND (:bstatus IS NULL OR BookingStatus = :bstatus)
          AND (:pstatus IS NULL OR PaymentStatus = :pstatus)
        ORDER BY CreatedAt DESC, BookingID DESC
        """,
        {
            "top": top,
            "cid": customer_id,
            "bstatus": booking_status,
            "pstatus": payment_status,
        },
    )
    return {
        "view": "analytics.vw_CustomerBookingHistory",
        "count": len(rows),
        "items": rows,
    }


@router.get("/low-stock")
def get_low_stock_alert_report(
    branch_id: int | None = Query(default=None, ge=1),
    category: str | None = Query(
        default=None,
        pattern="^(Beverage|Shuttlecock|Accessory|RentalGear)$",
    ),
    user: dict[str, Any] = Depends(require_roles("Staff", "Manager")),
):
    """Inventory alert report backed by analytics.vw_LowStockAlert."""
    rows = query_all(
        """
        SELECT
            v.ProductID, p.BranchID, v.BranchCode, v.BranchName,
            v.SKU, v.ProductName, v.Category, v.ItemKind,
            v.StockQuantity, v.ReorderLevel, v.ShortageQty
        FROM analytics.vw_LowStockAlert AS v
        INNER JOIN pos.Products AS p ON p.ProductID = v.ProductID
        WHERE (:bid IS NULL OR p.BranchID = :bid)
          AND (:cat IS NULL OR v.Category = :cat)
        ORDER BY v.StockQuantity ASC, v.ShortageQty DESC, v.ProductID ASC
        """,
        {"bid": branch_id, "cat": category},
    )
    return {
        "view": "analytics.vw_LowStockAlert",
        "count": len(rows),
        "items": rows,
    }


@router.get("/top-products")
def get_top_selling_products_report(
    branch_id: int | None = Query(default=None, ge=1),
    category: str | None = Query(
        default=None,
        pattern="^(Beverage|Shuttlecock|Accessory|RentalGear)$",
    ),
    top: int = Query(default=20, ge=1, le=200),
    user: dict[str, Any] = Depends(require_roles("Staff", "Manager")),
):
    """POS top-selling products report backed by analytics.vw_TopSellingProducts."""
    rows = query_all(
        """
        SELECT TOP (:top)
            ProductID, BranchID, BranchCode, BranchName,
            SKU, ProductName, Category, ItemKind,
            CurrentUnitPrice, StockQuantity,
            SaleCount, InvoiceCount, TotalQuantitySold,
            TotalRevenue, AvgUnitPrice
        FROM analytics.vw_TopSellingProducts
        WHERE (:bid IS NULL OR BranchID = :bid)
          AND (:cat IS NULL OR Category = :cat)
        ORDER BY TotalRevenue DESC, TotalQuantitySold DESC, ProductID ASC
        """,
        {"top": top, "bid": branch_id, "cat": category},
    )
    return {
        "view": "analytics.vw_TopSellingProducts",
        "count": len(rows),
        "items": rows,
    }


@router.get("/voucher-stats")
def get_voucher_effectiveness_report(
    is_active: bool | None = Query(default=None),
    top: int = Query(default=50, ge=1, le=200),
    user: dict[str, Any] = Depends(require_roles("Manager")),
):
    """Voucher effectiveness report backed by analytics.vw_VoucherEffectiveness."""
    rows = query_all(
        """
        SELECT TOP (:top)
            VoucherID, VoucherCode, Description, DiscountType, DiscountValue,
            MaxDiscountAmount, MinOrderAmount, ValidFrom, ValidTo, IsActive,
            MaxUsage, RecordedUsedCount, ActualUsageCount, UsageRatePercent,
            TotalDiscountAmount, TotalOrderRevenue
        FROM analytics.vw_VoucherEffectiveness
        WHERE (:active IS NULL OR IsActive = :active)
        ORDER BY ActualUsageCount DESC, TotalDiscountAmount DESC, VoucherID ASC
        """,
        {
            "top": top,
            "active": None if is_active is None else (1 if is_active else 0),
        },
    )
    return {
        "view": "analytics.vw_VoucherEffectiveness",
        "count": len(rows),
        "items": rows,
    }
