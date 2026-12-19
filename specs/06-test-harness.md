# ShuttleSlot — Spec 06: Hard Harness Gates, Spec-Driven Test Matrix & Circuit Breaker

> **Version:** 1.0.0  
> **Depends on:** `specs/00-constitution.md` → `specs/05-team-and-git-plan.md`  
> **Purpose:** Đảm bảo chất lượng tuyệt đối cho toàn bộ SQL Server Engine, FastAPI Backend và Core UI trước deadline **Chủ nhật 20/12/2026**, áp dụng cơ chế kiểm thử tự động tinh gọn (tối ưu cho Database + Web, không cồng kềnh như Mobile).

---

## 1. Bốn cổng kiểm định cứng (Hard Harness Gates: G1 → G4)

Mọi cột mốc hoàn thành Phase (hoặc trước khi merge PR / trước buổi bảo vệ) **BẮT BUỘC** phải vượt qua tuần tự các Gate tương ứng. Fail ở Gate nào thì dừng ngay (fail-fast), **tuyệt đối không bỏ qua Gate hoặc hạ tiêu chuẩn ràng buộc DB để ép test xanh**.

| Gate | Tên cổng | Phạm vi kiểm tra | Lệnh thực thi | Tiêu chí PASS (Exit Code = 0) | Thời gian dự kiến |
|---|---|---|---|---|---:|
| **G1** | **DB Clean Rebuild Gate** | Xóa sạch & dựng lại `ShuttleSlotDB` từ `00` → `08a` (+ tùy chọn `04b`, `08b`, `test_constraints.sql`) trên `.\SQLEXPRESS` | `python db/run_sql.py --reset` | 0 lỗi SQL; kiểm đếm khớp chính xác: 6 schemas, 27 bảng (+1 history), 6 functions, ≥5 views (gồm 1 Indexed View), 11 SPs, 6 triggers, 4 SQL roles | ~5–8 giây |
| **G2** | **DB Integrity, Concurrency & Security Gate** | Kiểm thử trực tiếp mọi hợp đồng SQL Server: Constraints, Filtered Unique Index (2-thread race condition), Triggers, Temporal `AS OF`, Indexed View `NOEXPAND`, Window/Stats SP, `EXECUTE AS USER` Role `DENY` PII | `pytest tests/test_db_contracts.py -v` | 100% test cases trong nhóm `TM-DB-*` PASS; 2-thread race test cho đúng **1 thắng / 1 lỗi `50001`** | ~5 giây |
| **G3** | **API E2E, RBAC & Demo Sandbox Gate** | Kiểm thử toàn bộ luồng nghiệp vụ qua FastAPI (`TestClient` nối thật `ShuttleSlotDB`): Guest SĐT, VietQR, Ví, Hủy/Hoàn, Đổi lịch, Recurring, PayLater, Staff POS, Bảo trì đổi sân, Manager Analytics, Admin `403` PII & SQLi Sandbox | `pytest tests/test_api_flows.py -v` | 100% test cases trong nhóm `TM-API-*` PASS; mọi mã lỗi `50001..50013` map đúng HTTP status theo `specs/04` | ~8 giây |
| **G4** | **Core UI Smoke & Clean Gate** | Kiểm tra 7 trang HTML lõi + JS/CSS serve qua FastAPI `StaticFiles` + kiểm tra nhanh 2 phút trên trình duyệt cho kịch bản Demo | `pytest tests/test_ui_smoke.py -v` | Tất cả 7 trang lõi & static assets trả `200 OK`, không 404, đủ DOM container chính cho Grid/Map/POS/Demo | ~2 giây |

### Lệnh chạy tổng hợp toàn bộ 4 Gates (One-Command Harness)
```powershell
python scripts/verify_gates.py
```
- Chạy tuần tự `G1 -> G2 -> G3 -> G4`, dừng ngay tại Gate đầu tiên bị fail.
- Xuất bảng tổng kết PASS/FAIL gọn gàng (dùng để chụp minh chứng đưa vào báo cáo môn học).
- Chế độ kiểm tra PR thành viên: `python scripts/verify_gates.py --with-team` (chạy thêm `04b_views_reporting_c.sql`, `08b_extra_sample_data.sql` và `db/tests/test_constraints.sql`).

---

## 2. Spec-Driven Test Matrix (Ánh xạ 1-1 từ Spec & Giáo trình DB)

Mọi test case dưới đây đều gắn trực tiếp với Business Rule (`BR-*`), Mã lỗi SQL (`50001..50013`, `229`) hoặc chủ đề giáo trình môn Database (`specs/00`):

### 2.1 Nhóm G1 & G2 — Database Contracts (`tests/test_db_contracts.py`)

| Test ID | Spec / Syllabus Ref | Kịch bản kiểm thử | Kết quả kỳ vọng bắt buộc |
|---|---|---|---|
| `TM-DB-01` | Schema & DDL (`02`) | Truy vấn `INFORMATION_SCHEMA` & `sys.objects` sau `G1` | Đủ 6 schemas, 27 bảng, 1 Temporal History `org.PricingRulesHistory`, 11 SPs, 6 Triggers, 6 Functions, 1 Indexed View |
| `TM-DB-02` | `BR-02`, `50004`, `50005` | Gọi `usp_CreateBooking` với slot quá khứ hoặc ngoài giờ `BranchOperatingHours` (vd `05:00` ngày thứ 3) | Throw `50005` (`SLOT_IN_PAST`) / `50004` (`OUTSIDE_OPERATING_HOURS`), không có dòng rác nào trong `Bookings`/`BookingSlots` |
| `TM-DB-03` | `BR-03`, `BR-04` | Đặt vắt khung giờ `16:30–18:00` (1 slot Normal + 2 slot Peak); sau đó UPDATE giá trong `org.PricingRules` | `UnitPrice` của 3 slot tính đúng từng phân đoạn; sau khi đổi giá, đơn cũ vẫn giữ nguyên giá cũ (`Price Snapshot`), đồng thời `FOR SYSTEM_TIME AS OF` truy vấn lại được giá cũ trong Temporal History! |
| `TM-DB-04` | `BR-06`, `50001` (**Concurrency**) | Mở **2 kết nối SQL Server song song (2 threads)** cùng gọi `usp_CreateBooking` vào cùng `(CourtID, PlayDate, SlotID)` tại cùng thời điểm | Đúng **1 thread thành công** (tạo Booking), đúng **1 thread bị chặn với lỗi `50001`** (`SLOT_ALREADY_BOOKED`); `COUNT(*)` trong `BookingSlots` với `SlotStatus IN ('Held','Booked')` bằng đúng `1` |
| `TM-DB-05` | `BR-07`, `50002` | Tạo đơn `PendingPayment`, chỉnh `HoldExpiresAt` lùi về quá khứ 1 phút rồi gọi `usp_ConfirmBookingPayment` | Throw `50002` (`BOOKING_HOLD_EXPIRED`), đơn chuyển `Expired`, slot chuyển `Released` và người khác đặt lại được ngay |
| `TM-DB-06` | `BR-07`, `50007` | Gọi `usp_ConfirmBookingPayment` với `PaymentMethod = 'Cash'` và `@ProcessedByStaffID = NULL` | Throw `50007` (`CASH_REQUIRES_STAFF`) |
| `TM-DB-07` | `BR-13`, `50006` | Khách hạng `Bronze`/`Silver` gọi `usp_CreateBooking` với `PaymentTerm = 'PayLater'`; khách `Gold` đặt vượt quá 2 đơn PayLater chưa trả | Đều bị chặn với lỗi `50006` (`PAY_LATER_NOT_ELIGIBLE`); khách `Gold` đặt đơn thứ 1 & 2 thành công (`Status = 'Confirmed'`) |
| `TM-DB-08` | `BR-09`, `BR-15` | Test `fn_CalculateRefundRate` & `usp_CancelBooking` ở 3 mốc: `>=24h` (100%), `12h` (50%), `2h` (0%) cho cả Customer (hoàn vào Ví) và Guest (`PendingBankTransfer`) | Số dư `WalletBalance` & `WalletTransactions(Refund)` khớp chính xác từng đồng; slot chuyển `Released` |
| `TM-DB-09` | `BR-10` (Reschedule) | Gọi `usp_RescheduleBooking` đổi từ slot giá thấp sang slot giá cao hơn (và ngược lại) | Slot cũ `Released`, slot mới `Booked`, hóa đơn cập nhật đúng chênh lệch trong cùng 1 Transaction |
| `TM-DB-10` | `BR-11` (Maintenance) | Gọi `usp_CreateMaintenanceAndDetectConflicts` khi có đơn trùng → sau đó gọi `usp_ReassignCourtForMaintenance` đổi sang sân VIP trống | Bảo trì tạo `PendingConflict`, đánh dấu `NeedsReassignment=1`, sau khi chuyển sân giữ nguyên `UnitPrice` cũ (miễn phí nâng hạng), tạo `Notification` và bảo trì tự kích hoạt `Active` |
| `TM-DB-11` | `BR-12` (Recurring + Table Var) | Gọi `usp_CreateRecurringBooking` cho chuỗi 4 ngày trong đó cố tình đặt trước 1 ngày gây trùng (`@SkipConflicts = 1`) | Tạo đúng 3 đơn hợp lệ kèm `RecurringDiscount = 5%`, bỏ qua đúng 1 ngày trùng |
| `TM-DB-12` | `BR-16`, `50010` (Trigger Multi-row) | Insert cùng lúc 2 dòng vào `pos.InvoiceProductItems` (kiểm tra multi-row `inserted`); sau đó thử mua số lượng > `StockQuantity` | Case hợp lệ: trừ đúng kho cả 2 sản phẩm & cập nhật `Invoices.PosSubtotal` + Computed `LineTotal`/`FinalAmount`. Case vượt kho: Trigger ROLLBACK & throw `50010` (`INSUFFICIENT_STOCK`), kho giữ nguyên |
| `TM-DB-13` | `BR-16`, `50012` (Rentals) | Thuê 2 cây vợt (`Rented`), thử gọi `pos.usp_CheckoutAndCompleteBooking` khi chưa trả → sau đó trả 1 bình thường + 1 hỏng (+ phí đền) rồi checkout | Chưa trả bị chặn `50012` (`UNRETURNED_RENTALS`); sau khi trả cập nhật đúng kho, cộng `DamageFee` vào `TotalRentalFee`/`RentalSubtotal` và hoàn tất hóa đơn |
| `TM-DB-14` | `BR-14` (Loyalty Trigger) | Thanh toán hóa đơn vượt mốc `2.000.000đ` cho khách `Bronze` | Trigger tự động cộng `TotalSpent`, cộng `LoyaltyPoints = FLOOR(Amount/10000)`, nâng `TierID` lên `Silver` và sinh `Notification('TierUpgraded')` |
| `TM-DB-15` | `50011` (Hard Delete Trigger) | Chạy `DELETE FROM org.Courts WHERE CourtID = 1` (sân đã có booking) | Trigger `INSTEAD OF DELETE` chặn lại với lỗi `50011` (`CANNOT_HARD_DELETE_COURT_WITH_BOOKINGS`) |
| `TM-DB-16` | Set Ops (`EXCEPT` & `INTERSECT`) | Gọi `booking.fn_GetAvailableSlots` và `booking.fn_GetCommonFreeSlots` | Không bao gồm slot đang `Held`/`Booked`/`Maintenance`; kết quả `INTERSECT` chỉ chứa slot trống đồng thời ở cả 2 sân |
| `TM-DB-17` | Indexed View & Window/Stats | Truy vấn `analytics.vw_BranchDailyRevenue_Indexed WITH (NOEXPAND)` và gọi `analytics.usp_GetManagerAnalytics` | Trả đủ 4 result sets: Mean, Median (`PERCENTILE_CONT(0.5)`), `VAR`, `STDEV`, Peak Hour Mode, `ROW_NUMBER`/`RANK`/`DENSE_RANK` không NULL/lỗi |
| `TM-DB-18` | **Security `DENY` PII (`229`)** | Chạy `EXECUTE AS USER = 'user_sys_admin_demo'` rồi `SELECT` trên `org.Branches`, `audit.AuditLogs`, `customer.Customers`, `booking.Bookings(GuestPhone)` | `org.Branches` & `audit.AuditLogs` thành công; `customer.Customers` và `GuestPhone` **BỊ TỪ CHỐI bởi SQL Server Error `229`**! |

### 2.2 Nhóm G3 — API Integration & RBAC (`tests/test_api_flows.py`)

| Test ID | Spec Ref | Kịch bản API E2E | Kết quả kỳ vọng bắt buộc |
|---|---|---|---|
| `TM-API-01` | `04` §4.1–4.2 | `GET /api/branches`, `GET /api/branches/1/grid`, `POST /api/auth/register`, `POST /api/auth/login` | `200/201`, trả tọa độ 3 chi nhánh, lưới slot 30p đúng giá, JWT hoạt động, không lộ `PasswordHash` |
| `TM-API-02` | `BR-08` (Guest SĐT) | Guest (không JWT) đặt sân bằng `guest_phone` → `confirm-payment` (`BankTransfer`) → `GET /api/bookings/lookup?phone=...` → `cancel` | Guest tạo đơn, thanh toán, tra cứu và hủy đơn thành công chỉ bằng SĐT |
| `TM-API-03` | `BR-15`, `BR-17` | Customer đăng nhập → `POST /api/me/wallet/topup` → đặt sân dùng `Voucher` + thanh toán `Wallet` | Giảm giá đúng, trừ ví đúng, phát sinh `WalletTransactions` & `Notifications` |
| `TM-API-04` | `BR-16` (Staff POS) | Đăng nhập Staff HN-HBT → Walk-in Cash booking → Check-in → Add POS product → Rent & Return racket → Checkout | `200`, hóa đơn `Paid`, Booking `Completed`, tồn kho giảm đúng |
| `TM-API-05` | `BR-11`, `BR-04` | Đăng nhập Manager → Tạo bảo trì trùng đơn → Reassign court → Cập nhật giá → `GET /api/manager/pricing/history?as_of=...` → `GET /api/manager/analytics` | Toàn bộ luồng `200 OK`, trả lịch sử Temporal & đủ 4 khối thống kê Analytics |
| `TM-API-06` | **RBAC & Admin PII** | Customer gọi `/api/manager/analytics` → `403`; Staff gọi `/api/admin/branches` → `403`; Admin gọi `/api/me/profile` hoặc `/api/staff/live-board` → `403` | Phân quyền RBAC kín 100%, Admin không thể đọc PII khách qua bất kỳ API nào |
| `TM-API-07` | **DB Lab Demo** | Admin gọi `POST /api/demo/concurrency-test`, `GET /api/demo/sqli-compare?keyword=' OR 1=1 --`, `GET /api/demo/role-privacy-proof` | Concurrency: 1 thắng / 1 `409`; SQLi: Vulnerable trả nhiều dòng / Parameterized trả 0 dòng (và từ chối nếu payload chứa `DROP`/`DELETE`); Role proof: trả nguyên lỗi `229` của SQL Server |

### 2.3 Nhóm G4 — Core UI Smoke (`tests/test_ui_smoke.py`)

| Test ID | Spec Ref | Kịch bản | Kết quả kỳ vọng |
|---|---|---|---|
| `TM-UI-01` | `03` §2 | HTTP GET 7 trang lõi (`index`, `booking`, `my-bookings`, `login`, `staff`, `manager`, `admin`) + `app.css`, `api.js`, `auth.js`, `utils.js` | Toàn bộ trả `200 OK`, `Content-Type` đúng (`text/html`, `text/css`, `application/javascript`), có đủ các phần tử DOM mốc (map container, grid container, demo buttons) |

---

## 3. Cơ chế Circuit Breaker (Chống sa lầy & Bảo vệ nhánh `main`)

### 3.1 CB-1: Dev / AI Loop Circuit Breaker (Giới hạn 3 lần thử)
- **Trigger:** Khi chạy một Gate (`G1`–`G4`) bị fail ở **cùng một lỗi / cùng một test case quá 3 lần sửa liên tiếp**.
- **Hành động bắt buộc khi Circuit Breaker ngắt (OPEN):**
  1. **Dừng ngay việc thử-sai mù quáng.**
  2. Đọc lại nguyên văn traceback / SQL Server error number + đối chiếu trực tiếp với `specs/02-database-spec.md` và `specs/04-api-architecture.md`.
  3. Xác định rõ lỗi thuộc **Spec drift** (code viết lệch Spec) hay **SQL Server Express limitation** (vd thiếu `WITH (NOEXPAND)`, thiếu `SET QUOTED_IDENTIFIER ON` khi tạo Indexed View/Filtered Index) → sửa tận gốc 1 lần dứt điểm rồi chạy lại từ `G1`.
- **Cấm tuyệt đối:** Không bao giờ tắt Trigger, xóa Constraint, bỏ `UX_BookingSlots_NoDoubleBook`, hay xóa test case để ép Gate chuyển xanh.

### 3.2 CB-2: PR Integration Gate (Kiểm tra trước khi merge vào nhánh chính)
Trước khi merge bất kỳ Pull Request nào vào `main` / `demo`:
1. **Kiểm tra phạm vi file theo phân công (`specs/05` Mục 2):**
   ```powershell
   git diff --name-only demo...HEAD
   ```
   Đảm bảo PR chỉ chỉnh sửa các file thuộc đúng phân hệ đã phân công để tránh merge conflict.
2. **Kiểm tra Gate G1 với toàn bộ script SQL:**
   ```powershell
   python db/run_sql.py --reset --with-team
   ```
   Đảm bảo toàn bộ script (`00` → `08a`, `04b`, `08b`, `test_constraints.sql`) chạy thành công với exit code `0` trước khi merge.

### 3.3 CB-3: Tính độc lập & Tái lập của Test (Deterministic Test Isolation)
- Mọi lần chạy `scripts/verify_gates.py` đều bắt đầu bằng `G1` (`--reset`) để đảm bảo database sạch chuẩn hóa trước khi chạy `G2` và `G3`.
- Các test tạo dữ liệu mới trong `G2`/`G3` sử dụng SĐT và ngày tương lai tách biệt (`+10` đến `+25` ngày) để không đụng dữ liệu seed lõi và chạy lại bao nhiêu lần kết quả vẫn giống hệt nhau.
