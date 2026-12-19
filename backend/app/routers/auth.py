from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.app.core.errors import raise_from_sql_error
from backend.app.core.security import create_access_token, hash_password, verify_password
from backend.app.db.session import execute_write, query_one

router = APIRouter(prefix="/api/auth", tags=["Auth"])


class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    phone: str = Field(..., min_length=9, max_length=15)
    email: str | None = Field(default=None, max_length=150)
    password: str = Field(..., min_length=6, max_length=100)


class LoginRequest(BaseModel):
    identifier: str = Field(..., min_length=2)  # Phone/Email for Customer OR Username for Staff/Manager/Admin
    password: str = Field(..., min_length=1)


@router.post("/register", status_code=201)
def register_customer(body: RegisterRequest):
    pwd_hash = hash_password(body.password)
    try:
        execute_write(
            """
            INSERT INTO customer.Customers (FullName, Phone, Email, PasswordHash, TierID)
            VALUES (:full_name, :phone, :email, :pwd_hash, 1)
            """,
            {
                "full_name": body.full_name.strip(),
                "phone": body.phone.strip(),
                "email": body.email.strip() if body.email else None,
                "pwd_hash": pwd_hash,
            },
        )
    except Exception as exc:
        raise_from_sql_error(exc)

    user = query_one(
        """
        SELECT c.CustomerID, c.FullName, c.Phone, c.Email, mt.TierName, c.WalletBalance, c.LoyaltyPoints
        FROM customer.Customers AS c
        INNER JOIN customer.MembershipTiers AS mt ON mt.TierID = c.TierID
        WHERE c.Phone = :phone
        """,
        {"phone": body.phone.strip()},
    )
    token = create_access_token({
        "sub": str(user["CustomerID"]),
        "role": "Customer",
        "customer_id": user["CustomerID"],
        "full_name": user["FullName"],
        "phone": user["Phone"],
    })
    return {"access_token": token, "token_type": "bearer", "user": {**user, "role": "Customer"}}


@router.post("/login")
def login(body: LoginRequest):
    ident = body.identifier.strip()

    # 1. Try StaffUsers (Staff / Manager / Admin) by Username
    staff = query_one(
        """
        SELECT StaffID, BranchID, Username, PasswordHash, FullName, Role, IsActive
        FROM org.StaffUsers
        WHERE Username = :ident
        """,
        {"ident": ident},
    )
    if staff:
        if not staff["IsActive"] or not verify_password(body.password, staff["PasswordHash"]):
            raise HTTPException(status_code=401, detail={"error_code": "INVALID_CREDENTIALS", "message": "Sai tên đăng nhập hoặc mật khẩu."})
        token = create_access_token({
            "sub": f"staff:{staff['StaffID']}",
            "role": staff["Role"],
            "staff_id": staff["StaffID"],
            "branch_id": staff["BranchID"],
            "username": staff["Username"],
            "full_name": staff["FullName"],
        })
        return {
            "access_token": token,
            "token_type": "bearer",
            "user": {
                "staff_id": staff["StaffID"],
                "branch_id": staff["BranchID"],
                "username": staff["Username"],
                "full_name": staff["FullName"],
                "role": staff["Role"],
            },
        }

    # 2. Try Customers by Phone or Email
    cust = query_one(
        """
        SELECT c.CustomerID, c.FullName, c.Phone, c.Email, c.PasswordHash, c.IsActive, c.IsDeleted,
               mt.TierName, mt.DiscountPercent, mt.AllowPayLater, mt.MaxUnpaidBookings,
               c.WalletBalance, c.LoyaltyPoints, c.TotalSpent
        FROM customer.Customers AS c
        INNER JOIN customer.MembershipTiers AS mt ON mt.TierID = c.TierID
        WHERE (c.Phone = :ident OR c.Email = :ident) AND c.IsDeleted = 0
        """,
        {"ident": ident},
    )
    if not cust or not cust["IsActive"] or not verify_password(body.password, cust["PasswordHash"]):
        raise HTTPException(status_code=401, detail={"error_code": "INVALID_CREDENTIALS", "message": "Sai số điện thoại/email hoặc mật khẩu."})

    token = create_access_token({
        "sub": str(cust["CustomerID"]),
        "role": "Customer",
        "customer_id": cust["CustomerID"],
        "full_name": cust["FullName"],
        "phone": cust["Phone"],
    })
    cust.pop("PasswordHash", None)
    return {"access_token": token, "token_type": "bearer", "user": {**cust, "role": "Customer"}}


@router.get("/demo-accounts")
def get_demo_accounts():
    """Returns quick-switch demo identities for defense presentation (password: Password123!)."""
    return {
        "default_password": "Password123!",
        "accounts": [
            {"label": "Khách Bronze (An)", "identifier": "0901000001", "role": "Customer"},
            {"label": "Khách Gold - PayLater (Cường)", "identifier": "0901000003", "role": "Customer"},
            {"label": "Khách Platinum (Vy)", "identifier": "0901000004", "role": "Customer"},
            {"label": "Lễ tân HN Bách Khoa", "identifier": "staff_hn1", "role": "Staff"},
            {"label": "Quản lý HN Bách Khoa", "identifier": "manager_hn1", "role": "Manager"},
            {"label": "System Admin (Chặn PII)", "identifier": "admin", "role": "Admin"},
        ],
    }
