from __future__ import annotations

from datetime import date
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from backend.app.core.errors import raise_from_sql_error
from backend.app.core.security import hash_password, require_roles
from backend.app.db.session import execute_write, query_all

router = APIRouter(prefix="/api/admin", tags=["System Admin (Strict PII-Free)"])


class CreateBranchRequest(BaseModel):
    branch_code: str = Field(..., min_length=2, max_length=20)
    branch_name: str = Field(..., min_length=2, max_length=150)
    city: str = Field(..., pattern="^(Hà Nội|TP\\. Hồ Chí Minh)$")
    address: str
    phone: str = Field(..., min_length=9, max_length=20)
    latitude: float
    longitude: float


class CreateStaffRequest(BaseModel):
    branch_id: int | None = None
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6, max_length=100)
    full_name: str = Field(..., min_length=2, max_length=100)
    role: str = Field(..., pattern="^(Staff|Manager|Admin)$")


class UpdateSettingRequest(BaseModel):
    setting_key: str
    setting_value: str


class CreateHolidayRequest(BaseModel):
    holiday_date: date
    holiday_name: str = Field(..., min_length=2, max_length=150)


@router.get("/branches")
def admin_list_branches(user: dict[str, Any] = Depends(require_roles("Admin"))):
    return {"branches": query_all("SELECT * FROM org.Branches WHERE IsDeleted = 0 ORDER BY BranchID")}


@router.post("/branches", status_code=201)
def admin_create_branch(body: CreateBranchRequest, user: dict[str, Any] = Depends(require_roles("Admin"))):
    try:
        execute_write(
            """
            INSERT INTO org.Branches (BranchCode, BranchName, City, Address, Phone, Latitude, Longitude)
            VALUES (:code, :name, :city, :addr, :phone, :lat, :lng)
            """,
            {
                "code": body.branch_code.strip().upper(), "name": body.branch_name.strip(),
                "city": body.city, "addr": body.address.strip(), "phone": body.phone.strip(),
                "lat": body.latitude, "lng": body.longitude,
            },
        )
        return {"message": "Đã tạo chi nhánh mới."}
    except Exception as exc:
        raise_from_sql_error(exc)


@router.get("/staff-users")
def admin_list_staff(user: dict[str, Any] = Depends(require_roles("Admin"))):
    rows = query_all(
        """
        SELECT s.StaffID, s.BranchID, b.BranchCode, s.Username, s.FullName, s.Role, s.IsActive, s.CreatedAt
        FROM org.StaffUsers AS s
        LEFT JOIN org.Branches AS b ON b.BranchID = s.BranchID
        ORDER BY s.StaffID
        """
    )
    return {"staff_users": rows}


@router.post("/staff-users", status_code=201)
def admin_create_staff(body: CreateStaffRequest, user: dict[str, Any] = Depends(require_roles("Admin"))):
    try:
        execute_write(
            """
            INSERT INTO org.StaffUsers (BranchID, Username, PasswordHash, FullName, Role)
            VALUES (:bid, :u, :ph, :fn, :role)
            """,
            {
                "bid": body.branch_id, "u": body.username.strip(),
                "ph": hash_password(body.password), "fn": body.full_name.strip(), "role": body.role,
            },
        )
        return {"message": "Đã tạo tài khoản nhân sự nội bộ."}
    except Exception as exc:
        raise_from_sql_error(exc)


class UpdateStaffRequest(BaseModel):
    role: str | None = Field(default=None, pattern="^(Staff|Manager|Admin)$")
    branch_id: int | None = None
    is_active: bool | None = None


@router.patch("/staff-users/{staff_id}")
def admin_update_staff(staff_id: int, body: UpdateStaffRequest, user: dict[str, Any] = Depends(require_roles("Admin"))):
    if staff_id == user.get("staff_id"):
        if body.is_active is False or (body.role is not None and body.role != "Admin"):
            raise HTTPException(
                status_code=403,
                detail={
                    "error_code": "CANNOT_MODIFY_SELF_ADMIN",
                    "message": "Không thể tự khóa hoặc tự hạ quyền tài khoản System Admin đang đăng nhập.",
                },
            )
    try:
        if body.role is not None:
            execute_write("UPDATE org.StaffUsers SET Role = :r WHERE StaffID = :id", {"r": body.role, "id": staff_id})
        if body.branch_id is not None:
            bid = None if body.branch_id == 0 else body.branch_id
            execute_write("UPDATE org.StaffUsers SET BranchID = :b WHERE StaffID = :id", {"b": bid, "id": staff_id})
        if body.is_active is not None:
            execute_write("UPDATE org.StaffUsers SET IsActive = :a WHERE StaffID = :id", {"a": 1 if body.is_active else 0, "id": staff_id})
        return {"message": "Đã cập nhật phân quyền nhân sự nội bộ."}
    except Exception as exc:
        raise_from_sql_error(exc)


@router.get("/settings")
def admin_get_settings(user: dict[str, Any] = Depends(require_roles("Admin"))):
    return {
        "settings": query_all("SELECT * FROM org.SystemSettings ORDER BY SettingKey"),
        "holidays": query_all("SELECT * FROM org.Holidays ORDER BY HolidayDate"),
    }


@router.put("/settings")
def admin_update_setting(body: UpdateSettingRequest, user: dict[str, Any] = Depends(require_roles("Admin"))):
    execute_write(
        "UPDATE org.SystemSettings SET SettingValue = :v, UpdatedAt = SYSDATETIME(), UpdatedByStaffID = :sid WHERE SettingKey = :k",
        {"v": body.setting_value, "sid": user["staff_id"], "k": body.setting_key},
    )
    return {"message": "Đã cập nhật tham số hệ thống."}


@router.post("/holidays", status_code=201)
def admin_add_holiday(body: CreateHolidayRequest, user: dict[str, Any] = Depends(require_roles("Admin"))):
    try:
        execute_write("INSERT INTO org.Holidays (HolidayDate, HolidayName) VALUES (:d, :n)", {"d": body.holiday_date, "n": body.holiday_name.strip()})
        return {"message": "Đã thêm ngày lễ."}
    except Exception as exc:
        raise_from_sql_error(exc)


@router.get("/audit-logs")
def admin_audit_logs(user: dict[str, Any] = Depends(require_roles("Admin"))):
    """Strictly PII-free Audit Logs."""
    rows = query_all("SELECT TOP (100) * FROM audit.AuditLogs ORDER BY AuditLogID DESC")
    return {"audit_logs": rows}
