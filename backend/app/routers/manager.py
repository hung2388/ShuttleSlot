from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from backend.app.core.errors import raise_from_sql_error
from backend.app.core.security import hash_password, require_roles
from backend.app.db.session import exec_sp_resultsets, execute_write, get_raw_pyodbc_conn, query_all, query_one

router = APIRouter(prefix="/api/manager", tags=["Manager Operations & Analytics"])


class CreateCourtRequest(BaseModel):
    branch_id: int
    court_code: str = Field(..., min_length=2, max_length=20)
    court_name: str = Field(..., min_length=2, max_length=100)
    court_type: str = Field(..., pattern="^(Standard|VIP|Competition)$")
    surface_type: str = Field(..., pattern="^(PVC|Wood|Cement)$")
    zone: str = "Khu A"
    is_indoor: bool = True
    has_ac: bool = False


class UpdateCourtRequest(BaseModel):
    court_name: str | None = None
    court_type: str | None = None
    status: str | None = Field(default=None, pattern="^(Active|Maintenance|Inactive)$")


class CreateMaintenanceRequest(BaseModel):
    court_id: int
    maintenance_date: date
    start_slot_id: int = Field(..., ge=1, le=36)
    end_slot_id: int = Field(..., ge=1, le=36)
    reason: str = Field(..., min_length=3, max_length=255)


class UpdatePricingRequest(BaseModel):
    pricing_rule_id: int
    price_per_slot: int = Field(..., ge=0)


class UpsertProductRequest(BaseModel):
    branch_id: int
    sku: str = Field(..., min_length=2, max_length=30)
    product_name: str = Field(..., min_length=2, max_length=120)
    category: str = Field(..., pattern="^(Beverage|Shuttlecock|Accessory|RentalGear)$")
    item_kind: str = Field(..., pattern="^(Consumable|Rental)$")
    unit_price: int = Field(..., ge=0)
    stock_quantity: int = Field(..., ge=0)
    reorder_level: int = Field(default=10, ge=0)


class UpdateStockRequest(BaseModel):
    unit_price: int | None = Field(default=None, ge=0)
    stock_quantity: int | None = Field(default=None, ge=0)


class CreateVoucherRequest(BaseModel):
    voucher_code: str = Field(..., min_length=3, max_length=30)
    description: str | None = None
    discount_type: str = Field(..., pattern="^(Percent|Fixed)$")
    discount_value: int = Field(..., gt=0)
    max_discount_amount: int | None = Field(default=None, ge=0)
    min_order_amount: int = Field(default=0, ge=0)
    valid_from: datetime
    valid_to: datetime
    max_usage: int = Field(..., gt=0)
    usage_per_user: int = Field(default=1, gt=0)


@router.get("/analytics")
def get_manager_analytics(
    branch_id: int | None = Query(default=None),
    from_date: date | None = Query(default=None),
    to_date: date | None = Query(default=None),
    user: dict[str, Any] = Depends(require_roles("Manager")),
):
    sets = exec_sp_resultsets(
        "EXEC analytics.usp_GetManagerAnalytics @BranchID = ?, @FromDate = ?, @ToDate = ?",
        (branch_id, from_date.isoformat() if from_date else None, to_date.isoformat() if to_date else None),
    )
    # Daily revenue series directly from Indexed View WITH (NOEXPAND)
    daily_series = query_all(
        """
        SELECT
            v.BranchID, b.BranchCode, v.InvoiceDate, v.PaidInvoiceCount,
            v.TotalCourtRevenue, v.TotalPosRevenue, v.TotalRentalRevenue, v.TotalNetRevenue
        FROM analytics.vw_BranchDailyRevenue_Indexed AS v WITH (NOEXPAND)
        INNER JOIN org.Branches AS b ON b.BranchID = v.BranchID
        WHERE (:bid IS NULL OR v.BranchID = :bid)
          AND (:fd IS NULL OR v.InvoiceDate >= :fd)
          AND (:td IS NULL OR v.InvoiceDate <= :td)
        ORDER BY v.InvoiceDate ASC
        """,
        {"bid": branch_id, "fd": from_date, "td": to_date},
    )
    cashflow_streams = query_all(
        """
        SELECT RevenueStream, SUM(Amount) AS TotalAmount
        FROM analytics.vw_UnifiedCashflow
        WHERE (:bid IS NULL OR BranchID = :bid)
        GROUP BY RevenueStream
        """,
        {"bid": branch_id},
    )
    return {
        "kpi_and_stats": sets[0][0] if sets and sets[0] else {},
        "peak_hour_mode": sets[1] if len(sets) > 1 else [],
        "court_rankings": sets[2] if len(sets) > 2 else [],
        "top_vip_customers": sets[3] if len(sets) > 3 else [],
        "daily_revenue_indexed_view": daily_series,
        "cashflow_streams_union_all": cashflow_streams,
    }


@router.get("/courts")
def list_manager_courts(branch_id: int | None = Query(default=None), user: dict[str, Any] = Depends(require_roles("Manager"))):
    rows = query_all(
        """
        SELECT c.*, b.BranchCode, b.BranchName
        FROM org.Courts AS c
        INNER JOIN org.Branches AS b ON b.BranchID = c.BranchID
        WHERE c.IsDeleted = 0 AND (:bid IS NULL OR c.BranchID = :bid)
        ORDER BY c.BranchID, c.CourtID
        """,
        {"bid": branch_id},
    )
    return {"courts": rows}


@router.post("/courts", status_code=201)
def create_court(body: CreateCourtRequest, user: dict[str, Any] = Depends(require_roles("Manager"))):
    try:
        execute_write(
            """
            INSERT INTO org.Courts (BranchID, CourtCode, CourtName, CourtType, SurfaceType, Zone, IsIndoor, HasAC)
            VALUES (:bid, :code, :name, :ctype, :stype, :zone, :indoor, :ac)
            """,
            {
                "bid": body.branch_id, "code": body.court_code.strip(), "name": body.court_name.strip(),
                "ctype": body.court_type, "stype": body.surface_type, "zone": body.zone,
                "indoor": 1 if body.is_indoor else 0, "ac": 1 if body.has_ac else 0,
            },
        )
        return {"message": "Đã thêm sân mới thành công."}
    except HTTPException:
        raise
    except Exception as exc:
        raise_from_sql_error(exc)


@router.patch("/courts/{court_id}")
def update_court(court_id: int, body: UpdateCourtRequest, user: dict[str, Any] = Depends(require_roles("Manager"))):
    try:
        if body.court_name:
            execute_write("UPDATE org.Courts SET CourtName = :v WHERE CourtID = :id", {"v": body.court_name, "id": court_id})
        if body.court_type:
            execute_write("UPDATE org.Courts SET CourtType = :v WHERE CourtID = :id", {"v": body.court_type, "id": court_id})
        if body.status:
            execute_write("UPDATE org.Courts SET Status = :v WHERE CourtID = :id", {"v": body.status, "id": court_id})
        return {"message": "Đã cập nhật sân."}
    except HTTPException:
        raise
    except Exception as exc:
        raise_from_sql_error(exc)


@router.delete("/courts/{court_id}")
def soft_delete_court(court_id: int, user: dict[str, Any] = Depends(require_roles("Manager"))):
    execute_write("UPDATE org.Courts SET IsDeleted = 1, Status = 'Inactive', DeletedAt = SYSDATETIME() WHERE CourtID = :id", {"id": court_id})
    return {"message": "Đã xóa mềm sân (Soft Delete)."}


@router.post("/maintenance")
def create_maintenance(body: CreateMaintenanceRequest, user: dict[str, Any] = Depends(require_roles("Manager"))):
    try:
        sets = exec_sp_resultsets(
            "EXEC org.usp_CreateMaintenanceAndDetectConflicts @CourtID=?, @MaintenanceDate=?, @StartSlotID=?, @EndSlotID=?, @Reason=?, @StaffID=?",
            (body.court_id, body.maintenance_date.isoformat(), body.start_slot_id, body.end_slot_id, body.reason, user["staff_id"]),
        )
        return {
            "maintenance": sets[0][0] if sets and sets[0] else {},
            "conflicts": sets[1] if len(sets) > 1 else [],
            "replacement_courts": sets[2] if len(sets) > 2 else [],
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise_from_sql_error(exc)


@router.get("/pricing")
def get_pricing_rules(branch_id: int | None = Query(default=None), user: dict[str, Any] = Depends(require_roles("Manager"))):
    rows = query_all(
        """
        SELECT p.PricingRuleID, p.BranchID, b.BranchCode, p.CourtType, p.DayCategory, p.TimeBand, p.PricePerSlot, p.IsActive
        FROM org.PricingRules AS p
        INNER JOIN org.Branches AS b ON b.BranchID = p.BranchID
        WHERE (:bid IS NULL OR p.BranchID = :bid)
        ORDER BY p.BranchID, p.CourtType, p.DayCategory, p.TimeBand
        """,
        {"bid": branch_id},
    )
    return {"pricing_rules": rows}


@router.put("/pricing")
def update_pricing_rule(body: UpdatePricingRequest, user: dict[str, Any] = Depends(require_roles("Manager"))):
    try:
        # Execute UPDATE on a clean autocommit pyodbc connection (IMPLICIT_TRANSACTIONS OFF,
        # @@TRANCOUNT = 0) so SQL Server Temporal Table records SysStartTime at the exact
        # UTC instant of this API call rather than an older pooled transaction start time.
        conn = get_raw_pyodbc_conn(autocommit=True)
        try:
            cur = conn.cursor()
            cur.execute(
                "UPDATE org.PricingRules SET PricePerSlot = ? WHERE PricingRuleID = ?",
                (body.price_per_slot, body.pricing_rule_id),
            )
            if cur.rowcount == 0:
                cur.close()
                raise HTTPException(
                    status_code=404,
                    detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy quy tắc giá cần cập nhật."},
                )
            cur.execute(
                """
                SELECT
                    CONVERT(VARCHAR(27), c.SysStartTime, 126) AS sys_start_time,
                    CASE
                        WHEN prev.PrevStart IS NOT NULL
                             AND CAST(CONVERT(VARCHAR(19), DATEADD(SECOND, -2, c.SysStartTime), 126) AS DATETIME2(7)) < prev.PrevStart
                        THEN CASE
                            WHEN CAST(CONVERT(VARCHAR(19), DATEADD(SECOND, -1, c.SysStartTime), 126) AS DATETIME2(7)) >= prev.PrevStart
                            THEN CONVERT(VARCHAR(19), DATEADD(SECOND, -1, c.SysStartTime), 126)
                            ELSE CONVERT(VARCHAR(27), prev.PrevStart, 126)
                        END
                        ELSE CONVERT(VARCHAR(19), DATEADD(SECOND, -2, c.SysStartTime), 126)
                    END AS before_utc
                FROM org.PricingRules AS c
                OUTER APPLY (
                    SELECT TOP 1 h.SysStartTime AS PrevStart
                    FROM org.PricingRules FOR SYSTEM_TIME ALL AS h
                    WHERE h.PricingRuleID = c.PricingRuleID
                      AND h.SysEndTime = c.SysStartTime
                      AND h.SysStartTime < c.SysStartTime
                    ORDER BY h.SysStartTime DESC
                ) AS prev
                WHERE c.PricingRuleID = ?
                """,
                (body.pricing_rule_id,),
            )
            ts_row = cur.fetchone()
            cur.close()
        finally:
            conn.close()

        sys_start_time = ts_row[0] if ts_row else None
        before_utc = ts_row[1] if ts_row else None
        return {
            "message": "Đã cập nhật bảng giá (Temporal History & AuditLog đã tự động ghi nhận).",
            "before_utc": before_utc,
            "pre_update_utc": before_utc,
            "sys_start_time": sys_start_time,
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise_from_sql_error(exc)


@router.get("/pricing/history")
def get_pricing_temporal_history(
    as_of: str = Query(..., description="UTC timestamp e.g. 2026-12-19T06:00:00 or 2026-12-19T06:00:00Z"),
    branch_id: int | None = Query(default=None),
    user: dict[str, Any] = Depends(require_roles("Manager")),
):
    """Queries SQL Server 2022/2025 Temporal Table using FOR SYSTEM_TIME AS OF!"""
    raw_as_of = as_of.strip()
    try:
        parsed_dt = datetime.fromisoformat(raw_as_of.replace("Z", "+00:00"))
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail={
                "error_code": "INVALID_TIMESTAMP",
                "message": "Mốc thời gian as_of không hợp lệ. Vui lòng dùng định dạng ISO 8601 UTC (ví dụ: 2026-12-19T06:00:00 hoặc 2026-12-19T06:00:00Z).",
            },
        )
    if parsed_dt.tzinfo is not None:
        parsed_dt = parsed_dt.astimezone(timezone.utc).replace(tzinfo=None)
    normalized_as_of = parsed_dt.isoformat(timespec="microseconds")

    try:
        rows = query_all(
            """
            DECLARE @as_of_dt DATETIME2(7) = CAST(:as_of AS DATETIME2(7));
            SELECT PricingRuleID, BranchID, CourtType, DayCategory, TimeBand, PricePerSlot, SysStartTime, SysEndTime
            FROM org.PricingRules FOR SYSTEM_TIME AS OF @as_of_dt
            WHERE (:bid IS NULL OR BranchID = :bid)
            ORDER BY BranchID, CourtType, DayCategory, TimeBand
            """,
            {"as_of": normalized_as_of, "bid": branch_id},
        )
        return {"as_of_utc": normalized_as_of, "count": len(rows), "pricing_rules": rows}
    except HTTPException:
        raise
    except Exception as exc:
        raise_from_sql_error(exc)


@router.get("/products")
def list_manager_products(
    branch_id: int | None = Query(default=None),
    user: dict[str, Any] = Depends(require_roles("Manager")),
):
    rows = query_all(
        """
        SELECT
            p.ProductID, p.BranchID, b.BranchCode, b.BranchName,
            p.SKU, p.ProductName, p.Category, p.ItemKind,
            p.UnitPrice, p.StockQuantity, p.ReorderLevel, p.IsActive
        FROM pos.Products AS p
        INNER JOIN org.Branches AS b ON b.BranchID = p.BranchID
        WHERE (:bid IS NULL OR p.BranchID = :bid)
        ORDER BY p.BranchID, p.ProductID DESC
        """,
        {"bid": branch_id},
    )
    return {"products": rows}


@router.post("/products", status_code=201)
def create_product(body: UpsertProductRequest, user: dict[str, Any] = Depends(require_roles("Manager"))):
    try:
        execute_write(
            """
            INSERT INTO pos.Products (BranchID, SKU, ProductName, Category, ItemKind, UnitPrice, StockQuantity, ReorderLevel, IsActive)
            VALUES (:bid, :sku, :name, :cat, :kind, :price, :stock, :reorder, 1)
            """,
            {
                "bid": body.branch_id, "sku": body.sku.strip(), "name": body.product_name.strip(),
                "cat": body.category, "kind": body.item_kind, "price": body.unit_price,
                "stock": body.stock_quantity, "reorder": body.reorder_level,
            },
        )
        return {"message": "Đã thêm sản phẩm POS."}
    except HTTPException:
        raise
    except Exception as exc:
        raise_from_sql_error(exc)


@router.patch("/products/{product_id}")
def update_product(product_id: int, body: UpdateStockRequest, user: dict[str, Any] = Depends(require_roles("Manager"))):
    try:
        if body.unit_price is not None:
            execute_write("UPDATE pos.Products SET UnitPrice = :p WHERE ProductID = :id", {"p": body.unit_price, "id": product_id})
        if body.stock_quantity is not None:
            execute_write("UPDATE pos.Products SET StockQuantity = :s WHERE ProductID = :id", {"s": body.stock_quantity, "id": product_id})
        return {"message": "Đã cập nhật sản phẩm."}
    except HTTPException:
        raise
    except Exception as exc:
        raise_from_sql_error(exc)


@router.get("/vouchers")
def list_vouchers(user: dict[str, Any] = Depends(require_roles("Manager"))):
    return {"vouchers": query_all("SELECT * FROM booking.Vouchers ORDER BY VoucherID DESC")}


@router.post("/vouchers", status_code=201)
def create_voucher(body: CreateVoucherRequest, user: dict[str, Any] = Depends(require_roles("Manager"))):
    try:
        execute_write(
            """
            INSERT INTO booking.Vouchers (
                VoucherCode, Description, DiscountType, DiscountValue, MaxDiscountAmount,
                MinOrderAmount, ValidFrom, ValidTo, MaxUsage, UsagePerUser
            )
            VALUES (:code, :desc, :dtype, :dval, :maxd, :minord, :vf, :vt, :maxu, :upu)
            """,
            {
                "code": body.voucher_code.strip().upper(), "desc": body.description,
                "dtype": body.discount_type, "dval": body.discount_value,
                "maxd": body.max_discount_amount, "minord": body.min_order_amount,
                "vf": body.valid_from, "vt": body.valid_to,
                "maxu": body.max_usage, "upu": body.usage_per_user,
            },
        )
        return {"message": "Đã tạo mã Voucher mới."}
    except HTTPException:
        raise
    except Exception as exc:
        raise_from_sql_error(exc)


class ManagerCreateStaffRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6, max_length=100)
    full_name: str = Field(..., min_length=2, max_length=100)


class ManagerToggleStaffRequest(BaseModel):
    is_active: bool


@router.get("/staff")
def manager_list_branch_staff(user: dict[str, Any] = Depends(require_roles("Manager"))):
    """Manager views Staff in their branch (cannot modify Admin/Manager)."""
    bid = user.get("branch_id")
    rows = query_all(
        """
        SELECT s.StaffID, s.BranchID, b.BranchCode, b.BranchName, s.Username, s.FullName, s.Role, s.IsActive, s.CreatedAt
        FROM org.StaffUsers AS s
        LEFT JOIN org.Branches AS b ON b.BranchID = s.BranchID
        WHERE s.Role = 'Staff' AND (:bid IS NULL OR s.BranchID = :bid)
        ORDER BY s.StaffID
        """,
        {"bid": bid},
    )
    return {"branch_id": bid, "staff_users": rows}


@router.post("/staff", status_code=201)
def manager_create_branch_staff(body: ManagerCreateStaffRequest, user: dict[str, Any] = Depends(require_roles("Manager"))):
    """Manager creates a new Staff account strictly assigned to their own branch."""
    bid = user.get("branch_id") or 1
    try:
        execute_write(
            """
            INSERT INTO org.StaffUsers (BranchID, Username, PasswordHash, FullName, Role)
            VALUES (:bid, :u, :ph, :fn, 'Staff')
            """,
            {"bid": bid, "u": body.username.strip(), "ph": hash_password(body.password), "fn": body.full_name.strip()},
        )
        return {"message": "Đã tạo tài khoản Lễ tân (Staff) mới cho chi nhánh."}
    except HTTPException:
        raise
    except Exception as exc:
        raise_from_sql_error(exc)


@router.patch("/staff/{staff_id}")
def manager_toggle_branch_staff(staff_id: int, body: ManagerToggleStaffRequest, user: dict[str, Any] = Depends(require_roles("Manager"))):
    bid = user.get("branch_id")
    target = query_one("SELECT StaffID, BranchID, Role FROM org.StaffUsers WHERE StaffID = :id", {"id": staff_id})
    if not target or target["Role"] != "Staff" or (bid is not None and target["BranchID"] != bid):
        raise HTTPException(status_code=403, detail={"error_code": "FORBIDDEN", "message": "Manager chỉ được khóa/mở tài khoản Staff thuộc chi nhánh mình quản lý."})
    execute_write("UPDATE org.StaffUsers SET IsActive = :act WHERE StaffID = :id", {"act": 1 if body.is_active else 0, "id": staff_id})
    return {"message": "Đã cập nhật trạng thái nhân viên."}
