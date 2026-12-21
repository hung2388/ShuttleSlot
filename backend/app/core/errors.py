from __future__ import annotations

import re
from fastapi import HTTPException

SQL_ERROR_MAP: dict[str, tuple[int, str, str]] = {
    "50001": (409, "SLOT_ALREADY_BOOKED", "Khung giờ này vừa được người khác đặt. Vui lòng chọn khung giờ khác."),
    "SLOT_ALREADY_BOOKED": (409, "SLOT_ALREADY_BOOKED", "Khung giờ này vừa được người khác đặt. Vui lòng chọn khung giờ khác."),
    "50002": (409, "BOOKING_HOLD_EXPIRED", "Đã quá 15 phút giữ chỗ, đơn đã hết hạn. Vui lòng đặt lại."),
    "BOOKING_HOLD_EXPIRED": (409, "BOOKING_HOLD_EXPIRED", "Đã quá 15 phút giữ chỗ, đơn đã hết hạn. Vui lòng đặt lại."),
    "50003": (400, "INSUFFICIENT_WALLET_BALANCE", "Số dư ví không đủ để thực hiện thanh toán."),
    "INSUFFICIENT_WALLET_BALANCE": (400, "INSUFFICIENT_WALLET_BALANCE", "Số dư ví không đủ để thực hiện thanh toán."),
    "WALLET_REQUIRES_CUSTOMER_ACCOUNT": (400, "WALLET_REQUIRES_CUSTOMER_ACCOUNT", "Thanh toán bằng Ví yêu cầu đăng nhập tài khoản."),
    "50004": (400, "OUTSIDE_OPERATING_HOURS", "Khung giờ chọn nằm ngoài giờ hoạt động của chi nhánh hoặc sân không hợp lệ."),
    "OUTSIDE_OPERATING_HOURS": (400, "OUTSIDE_OPERATING_HOURS", "Khung giờ chọn nằm ngoài giờ hoạt động của chi nhánh."),
    "CROSS_MIDNIGHT_NOT_ALLOWED": (400, "CROSS_MIDNIGHT_NOT_ALLOWED", "Không thể đặt xuyên qua nửa đêm trong cùng một đơn."),
    "50005": (400, "SLOT_IN_PAST", "Không thể đặt khung giờ đã trôi qua."),
    "SLOT_IN_PAST": (400, "SLOT_IN_PAST", "Không thể đặt khung giờ đã trôi qua."),
    "50006": (403, "PAY_LATER_NOT_ELIGIBLE", "Chỉ hội viên hạng Gold/Platinum trong hạn mức mới được dùng Play-Now-Pay-Later."),
    "PAY_LATER_NOT_ELIGIBLE": (403, "PAY_LATER_NOT_ELIGIBLE", "Chỉ hội viên hạng Gold/Platinum trong hạn mức mới được dùng Play-Now-Pay-Later."),
    "50007": (403, "CASH_REQUIRES_STAFF", "Thanh toán tiền mặt chỉ áp dụng tại quầy bởi nhân viên."),
    "CASH_REQUIRES_STAFF": (403, "CASH_REQUIRES_STAFF", "Thanh toán tiền mặt chỉ áp dụng tại quầy bởi nhân viên."),
    "50008": (400, "INVALID_VOUCHER", "Mã giảm giá không hợp lệ, đã hết hạn hoặc hết lượt sử dụng."),
    "INVALID_VOUCHER": (400, "INVALID_VOUCHER", "Mã giảm giá không hợp lệ, đã hết hạn hoặc hết lượt sử dụng."),
    "50009": (409, "COURT_UNDER_MAINTENANCE", "Sân đang trong thời gian bảo trì."),
    "COURT_UNDER_MAINTENANCE": (409, "COURT_UNDER_MAINTENANCE", "Sân đang trong thời gian bảo trì."),
    "50010": (409, "INSUFFICIENT_STOCK", "Không đủ số lượng tồn kho cho sản phẩm/dụng cụ này."),
    "INSUFFICIENT_STOCK": (409, "INSUFFICIENT_STOCK", "Không đủ số lượng tồn kho cho sản phẩm/dụng cụ này."),
    "50011": (409, "CANNOT_HARD_DELETE", "Không thể xóa cứng dữ liệu đã có giao dịch. Hãy dùng xóa mềm (Soft Delete)."),
    "CANNOT_HARD_DELETE_COURT_WITH_BOOKINGS": (409, "CANNOT_HARD_DELETE", "Không thể xóa cứng sân đã có lịch đặt."),
    "50012": (409, "UNRETURNED_RENTALS", "Khách chưa trả hết dụng cụ thuê, chưa thể hoàn tất hóa đơn."),
    "UNRETURNED_RENTALS": (409, "UNRETURNED_RENTALS", "Khách chưa trả hết dụng cụ thuê, chưa thể hoàn tất hóa đơn."),
    "50013": (400, "INVALID_OPERATION", "Trạng thái hoặc dữ liệu không hợp lệ cho thao tác này."),
    "CANCEL_OR_RESCHEDULE_NOT_ALLOWED": (400, "CANCEL_OR_RESCHEDULE_NOT_ALLOWED", "Trạng thái đơn hoặc thời gian hiện tại không cho phép hủy/đổi lịch."),
    "UQ_StaffUsers_Username": (409, "DUPLICATE_USERNAME", "Tên đăng nhập nội bộ này đã tồn tại trong hệ thống. Vui lòng chọn tên đăng nhập khác."),
    "2601": (409, "DUPLICATE_KEY", "Dữ liệu bị trùng khóa duy nhất."),
    "2627": (409, "DUPLICATE_KEY", "Dữ liệu bị trùng khóa duy nhất."),
    "229": (403, "DB_PERMISSION_DENIED", "SQL Server từ chối quyền truy cập (DENY)."),
}


def raise_from_sql_error(exc: Exception) -> None:
    raw = str(exc)
    for key, (status, code, message) in SQL_ERROR_MAP.items():
        if key in raw:
            raise HTTPException(
                status_code=status,
                detail={"error_code": code, "message": message, "detail": raw[:300]},
            )
    # Match SQL Server error number pattern e.g. (50001)
    m = re.search(r"\((\d{3,5})\)", raw)
    if m and m.group(1) in SQL_ERROR_MAP:
        status, code, message = SQL_ERROR_MAP[m.group(1)]
        raise HTTPException(
            status_code=status,
            detail={"error_code": code, "message": message, "detail": raw[:300]},
        )
    raise HTTPException(
        status_code=500,
        detail={"error_code": "DATABASE_ERROR", "message": "Lỗi cơ sở dữ liệu.", "detail": raw[:300]},
    )
