# Playbook Thành viên C — Reporting Views, Constraint QA & Trang UI phụ

> **Nguyên tắc vàng:** Bạn CHỈ làm việc trên các file thuộc quyền sở hữu của mình (`db/04b_views_reporting_c.sql`, `db/tests/test_constraints.sql`, `frontend/pricing.html`, `frontend/profile.html`, `frontend/about.html`). Không sửa file lõi trong `backend/` hay `db/00`–`08a`.

## Nhiệm vụ 1: Reporting Views (`db/04b_views_reporting_c.sql`)
1. Kiểm tra 3 View mẫu đã có sẵn khung: `analytics.vw_BranchCourtCatalog`, `analytics.vw_CustomerBookingHistory`, `analytics.vw_LowStockAlert`.
2. Chạy thử `SELECT * FROM analytics.vw_LowStockAlert;` trong SSMS, hiểu rõ các phép `INNER JOIN`, `LEFT JOIN`, `STRING_AGG`, `GROUP BY`.
3. Tạo nhánh `feat/c-reporting-views`, commit & mở PR.

## Nhiệm vụ 2: Script kiểm thử ràng buộc (`db/tests/test_constraints.sql`)
1. Bổ sung thêm 3–4 khối `BEGIN TRY ... END TRY BEGIN CATCH ... END CATCH` test: trùng `VoucherCode`, trùng `SKU` trong cùng chi nhánh, `EndSlotID < StartSlotID` trong `CourtMaintenance`.
2. Chạy trong SSMS thấy toàn bộ in ra `[PASS]` → tạo nhánh `feat/c-constraint-tests`, commit & mở PR.

## Nhiệm vụ 3: 3 trang UI phụ (`frontend/pricing.html`, `profile.html`, `about.html`)
1. Copy khung `<head>` và `<div id="ss-navbar"></div>` từ `frontend/index.html`.
2. Gọi các API đã viết sẵn:
   - `pricing.html` → `GET /api/branches` & `GET /api/branches/{id}/pricing`
   - `profile.html` → `GET /api/me/profile` & `GET /api/me/wallet` & `POST /api/me/wallet/topup`
   - `about.html` → `GET /api/branches` & `GET /api/reviews`
3. Tạo nhánh `feat/c-secondary-pages`, commit & mở PR.
