# ShuttleSlot — Spec 00: Project Constitution & Engineering Standards

> **Version:** 1.0.0  
> **Status:** Approved Baseline (Single Source of Truth)  
> **Project:** Badminton Court Booking & Management System (**ShuttleSlot**)  
> **Target Milestone:** Complete Core System by **Sunday, 2026-12-20**

---

## 1. Mục tiêu dự án & Nguyên tắc Spec-Driven Development (SDD)

ShuttleSlot là hệ thống đặt sân cầu lông đa chi nhánh và quản lý vận hành sân (POS, bảng giá động, lịch cố định, hội viên, ví nội bộ, phân tích doanh thu), được thiết kế **ưu tiên chất lượng Cơ sở dữ liệu (Database-First Engineering)** cho môn học Cơ sở dữ liệu, đồng thời đảm bảo thực tế, chuyên nghiệp và chạy được trọn vẹn từ đầu tới cuối.

### 5 Nguyên tắc bất di bất dịch (Non-Negotiable Constitution)
1. **Spec là nguồn chân lý duy nhất (Single Source of Truth):** Mọi bảng SQL, Stored Procedure, Trigger, View, API Endpoint và trang HTML đều phải tuân thủ đúng tên định danh và hợp đồng đã định nghĩa trong bộ `specs/00`–`specs/06`. Không tự ý sửa schema ngoài Spec.
2. **Database nắm quyền toàn vẹn (Database-Enforced Integrity):** Mọi bất biến cốt lõi (chống đặt trùng lịch, số dư ví không âm, tồn kho không âm, giá không âm, không đặt xuyên nửa đêm, bảo mật PII với System Admin) **PHẢI** được cưỡng chế trực tiếp tại **SQL Server** (Constraints, Filtered Unique Index, Stored Procedures, Triggers, Schema+Role+`DENY`), không chỉ kiểm tra ở tầng Python/JS.
3. **Ứng dụng kiến thức môn học một cách tự nhiên:** 100% danh mục kiến thức môn học phải xuất hiện trong tính năng thật có giá trị nghiệp vụ — không viết code đối phó gượng ép.
4. **An toàn chống SQL Injection 100% ở hệ thống thật:** Mọi truy vấn từ FastAPI tới SQL Server đều dùng Parameterized Query hoặc Stored Procedure. Duy nhất endpoint sandbox read-only tại tab **DB Lab Demo** mới minh họa đối chiếu Vulnerable vs Parameterized trên bảng `org.Courts` công khai.
5. **Modular Parallel Architecture & Hard Gates:** Các phân hệ lõi (Core DB, Core Seed, Core Backend, Core UI) và các phân hệ mở rộng được tách biệt theo file độc lập để các thành viên phát triển song song không xung đột merge, và mọi mốc hoàn thành đều phải vượt qua 4 cổng kiểm định cứng `G1`–`G4` trong `specs/06-test-harness.md`.

---

## 2. Môi trường thực tế & Tech Stack đã xác minh

Kết quả kiểm tra trực tiếp trên máy phát triển Windows:

| Thành phần | Giá trị thực tế đã xác minh | Ghi chú triển khai |
|---|---|---|
| **OS** | Windows (PowerShell 5.1) | Dùng đường dẫn tương đối trong code |
| **Database Engine** | Microsoft SQL Server 2025 (RTM) — Express Edition (64-bit) *(tương thích 100% SQL Server 2022 T-SQL)* | Instance name: **`.\SQLEXPRESS`** |
| **DB Auth Mode** | Windows Authentication (`IsIntegratedSecurityOnly = 1`) | Kết nối qua `Trusted_Connection=yes`; hỗ trợ cấu hình `.env` chuyển sang SQL Auth nếu bật Mixed Mode |
| **ODBC Driver** | `ODBC Driver 18 for SQL Server` (64-bit) *(có sẵn cả 17 & 18)* | Bắt buộc kèm `TrustServerCertificate=yes` cho ODBC 18 local |
| **CLI Tool** | `sqlcmd.exe` (ODBC 18 Client SDK) & SSMS | Toàn bộ script SQL chạy trực tiếp được bằng cả SSMS lẫn `sqlcmd`/Python runner |
| **Python** | `Python 3.12.10` | Tạo môi trường ảo `.venv` riêng cho project |
| **Backend** | FastAPI + Uvicorn + Pydantic v2 + SQLAlchemy 2.x + `pyodbc` + `PyJWT` + `bcrypt` | Kiến trúc Hybrid: ORM cho CRUD đơn giản, SP/View/TVF cho mọi nghiệp vụ giao dịch & báo cáo |
| **Frontend** | HTML5 + CSS3 + Vanilla JS + Bootstrap 5.3 + Bootstrap Icons + Leaflet.js (OpenStreetMap) + Chart.js (CDN) | Phục vụ trực tiếp từ FastAPI `StaticFiles` (cùng origin `http://127.0.0.1:8000`, không dính lỗi CORS) |

### 3 Lưu ý kỹ thuật bắt buộc cho SQL Server Express Edition
1. **Không dùng SQL Server Agent:** Express Edition không hỗ trợ SQL Agent Job. Việc dọn đơn `PendingPayment` quá hạn 15 phút (`booking.usp_ExpireUnpaidBookings`) được thực thi kép: (a) background loop mỗi 60 giây trong FastAPI lifespan, và (b) gọi on-demand ngay đầu các SP đặt sân / xem lịch trống.
2. **Indexed View bắt buộc dùng `WITH (NOEXPAND)`:** Express Edition cho phép tạo và duy trì Clustered Index trên View (`WITH SCHEMABINDING`), nhưng để Query Optimizer sử dụng trực tiếp index đó (thay vì bung lại bảng gốc) phải chỉ định hint `WITH (NOEXPAND)`.
3. **Demo phân quyền chạy ngay trên Windows Auth:** Script phân quyền dùng `CREATE USER ... WITHOUT LOGIN` gắn vào Database Roles + `EXECUTE AS USER = '...'` để chạy kiểm chứng `GRANT / DENY / REVOKE` ngay lập tức trong SSMS mà không cần đổi Server Authentication Mode (kèm khối lệnh `CREATE LOGIN` chú thích sẵn cho Mixed Mode).

---

## 3. Bảng ánh xạ 100% Giáo trình môn Database vào ShuttleSlot (Slide Map)

Bảng này là kim chỉ nam để trình bày trực tiếp trên slide bảo vệ ("Kiến thức môn học được áp dụng ở đâu trong ShuttleSlot?"):

| # | Chủ đề giáo trình môn học | Vị trí áp dụng thực tế trong ShuttleSlot | Tên đối tượng SQL cụ thể |
|---|---|---|---|
| 1 | `CREATE / ALTER / DROP`, `PK / FK / CHECK / UNIQUE / DEFAULT`, `IDENTITY`, **Computed Columns** | Toàn bộ 27 bảng trong 6 schema; script `02_constraints_alter.sql` dùng `ALTER TABLE ADD CONSTRAINT`; cột tính toán lưu vật lý (`PERSISTED`) cho thời lượng slot, thành tiền POS, tổng giảm giá & tổng hóa đơn | `org.TimeSlots.SlotDurationMinutes`, `booking.Invoices.TotalDiscount`, `booking.Invoices.FinalAmount`, `pos.InvoiceProductItems.LineTotal`, `pos.EquipmentRentals.TotalRentalFee` |
| 2 | **DateTime, SELECT, JOIN, Phép tập hợp (`UNION`, `INTERSECT`, `EXCEPT`), `GROUP BY / HAVING`, Subquery, `CASE`** | Tìm sân trống bằng **`EXCEPT`** (Tất cả slot mở cửa `EXCEPT` đã đặt `EXCEPT` bảo trì); tìm khung giờ rảnh chung nhiều sân/nhiều ngày Recurring bằng **`INTERSECT`**; tổng hợp dòng tiền sân + POS + thuê vợt bằng **`UNION ALL`**; phân loại giờ vàng/thường bằng `CASE`; lọc khách VIP/sản phẩm bán chạy bằng `GROUP BY / HAVING` & correlated subquery | `booking.fn_GetAvailableSlots`, `booking.fn_GetCommonFreeSlots`, `analytics.vw_UnifiedCashflow`, `analytics.usp_GetManagerAnalytics` |
| 3 | **DML (`INSERT`, `UPDATE`, `DELETE`) & `ON DELETE/UPDATE CASCADE`** | Dùng `ON DELETE CASCADE` ở quan hệ phụ thuộc hoàn toàn (`org.CourtAmenities`, `customer.Notifications`); cố tình dùng `ON DELETE NO ACTION` ở dữ liệu giao dịch (`booking.Bookings`, `booking.Invoices`, `booking.Payments`) để bảo vệ sổ sách kế toán | `FK_CourtAmenities_Court`, `FK_Notifications_Customer`, `FK_Bookings_Branch` |
| 4 | **SQL Injection** (nối chuỗi vs Parameterized Query) | 100% API thật dùng Parameterized Query / SP; có **SQL Injection Sandbox** an toàn (chỉ đọc bảng `org.Courts`) trong tab **DB Lab Demo** để gõ `' OR 1=1 --` so sánh trực tiếp trước hội đồng | `GET /api/demo/sqli-compare` |
| 5 | **ERD, Tách M:N, Chuẩn hóa 1NF–3NF** | 4 bảng tách M:N rõ ràng (`org.CourtAmenities`, `booking.BookingSlots`, `booking.VoucherUsages`, `pos.InvoiceProductItems`); chứng minh đầy đủ 1NF → 2NF → 3NF và lý giải cột tổng hợp đồng bộ bằng Trigger | Xem `specs/02-database-spec.md` Mục 4 |
| 6 | **Index** (B-Tree Clustered/Non-Clustered, Unique, Filtered, Covering `INCLUDE` + so sánh Hash) | Clustered PK `INT IDENTITY(1,1)`; **Filtered Unique Index** chặn double-booking vật lý; Covering Index `INCLUDE` cho lịch ngày & hóa đơn; kịch bản benchmark 50.000+ dòng (`SET STATISTICS IO, TIME ON`); bảng so sánh B-Tree vs Hash Index trong Spec & Slide | `UX_BookingSlots_NoDoubleBook`, `IX_BookingSlots_BranchDate_Cover`, `IX_Invoices_BranchCreated_Cover` |
| 7 | **View & Indexed View (`WITH SCHEMABINDING`)** | 7 Views nghiệp vụ + **1 Indexed View** tổng hợp doanh thu chi nhánh theo ngày (`WITH SCHEMABINDING`, `COUNT_BIG(*)`, `UNIQUE CLUSTERED INDEX`), truy vấn bằng `WITH (NOEXPAND)` | `analytics.vw_BranchDailyRevenue_Indexed` + 7 views báo cáo |
| 8 | **Stored Procedures & Triggers (`inserted`/`deleted`)** | 11 Stored Procedures giao dịch/báo cáo + 6 Triggers multi-row xử lý đúng tập `inserted`/`deleted` (tự trừ tồn kho POS, đồng bộ tổng hóa đơn, ghi `AuditLogs`, chặn xóa cứng có booking, xét nâng hạng thành viên) | `booking.usp_CreateBooking`, `pos.trg_InvoiceProductItems_StockAndTotal`, `audit.trg_PricingRules_Audit`... |
| 9 | **Scalar Function, Table Variable (`@TableVar`), Inline & Multi-statement TVF** | Scalar Function tính giá 1 slot theo loại ngày/khung giờ & hàm tính tỷ lệ hoàn hủy; Inline TVF lấy slot trống (`EXCEPT`); Multi-statement TVF sinh chuỗi ngày Recurring dùng **`@Dates TABLE`**; Table Variable `@RequestedSlots TABLE` trong SP đặt nhiều slot | `org.fn_GetSlotUnitPrice`, `booking.fn_CalculateRefundRate`, `booking.fn_GetAvailableSlots`, `booking.fn_ExpandRecurringDates` |
| 10 | **Phân quyền SQL Server** (`Login`, `User`, `Role`, `GRANT / DENY / REVOKE`, **Schema + Role**) | 6 Schemas (`org`, `customer`, `booking`, `pos`, `analytics`, `audit`) + 4 DB Roles (`role_customer`, `role_staff`, `role_manager`, `role_sys_admin`). Đặc biệt: **`DENY SELECT` toàn bộ schema `customer` và cột PII `GuestName/GuestPhone`** đối với `role_sys_admin`! | `db/07_security_roles.sql` |
| 11 | **Window Functions & Thống kê** (`ROW_NUMBER`, `RANK`, `DENSE_RANK`, Mean `AVG`, Median `PERCENTILE_CONT(0.5)`, Mode, `VAR`, `STDEV`) | Tích hợp trực tiếp vào **Dashboard Phân tích Chủ sân** & Tab DB Lab Demo: xếp hạng sân & khách VIP, giá trị hóa đơn trung bình vs trung vị, khung giờ Mode đông nhất, phương sai & độ lệch chuẩn doanh thu ngày | `analytics.usp_GetManagerAnalytics` |
| 12 | **Concurrency Control & Temporal Tables (SQL Server 2022/2025 Bonus)** | `UPDLOCK, HOLDLOCK` + `sp_getapplock` + Filtered Unique Index chống double-booking; bật **`SYSTEM_VERSIONING = ON`** trên `org.PricingRules` để truy vấn bảng giá lịch sử bằng `FOR SYSTEM_TIME AS OF` | `booking.usp_CreateBooking`, `org.PricingRules` / `org.PricingRulesHistory` |

---

## 4. Quy chuẩn đặt tên & Mã nguồn (Coding, SQL & Git Standards)

### 4.1 SQL Server Naming Conventions
- **Schemas:** `lowercase` ngắn gọn: `org`, `customer`, `booking`, `pos`, `analytics`, `audit`.
- **Tables & Columns:** `PascalCase`, bảng số nhiều (`Branches`, `BookingSlots`, `InvoiceProductItems`), khóa chính `<SingularName>ID` (`BranchID`, `BookingSlotID`).
- **Stored Procedures:** `<schema>.usp_<Verb><Noun>` (vd: `booking.usp_CreateBooking`).
- **Functions:** `<schema>.fn_<Verb><Noun>` (vd: `org.fn_GetSlotUnitPrice`).
- **Views:** `analytics.vw_<Name>` (vd: `analytics.vw_BranchDailyRevenue_Indexed`).
- **Triggers:** `<schema>.trg_<Table>_<Action>` (vd: `pos.trg_InvoiceProductItems_AfterInsert`).
- **Constraints & Indexes:**
  - `PK_<Table>`
  - `FK_<ChildTable>_<ParentTable>`
  - `UQ_<Table>_<Column>`
  - `CK_<Table>_<Rule>`
  - `DF_<Table>_<Column>`
  - `IX_<Table>_<Columns>` / `UX_<Table>_<Purpose>` (Unique / Filtered Unique)
- **Thứ tự file SQL chạy 1 phát trong SSMS hoặc Python Runner:**
  - `db/00_create_db.sql`
  - `db/01_schemas_and_tables.sql`
  - `db/02_constraints_and_indexes.sql`
  - `db/03_functions.sql`
  - `db/04_views.sql` *(core views + Indexed View)*
  - `db/04b_views_reporting_c.sql` *(file riêng của Thành viên C)*
  - `db/05_stored_procedures.sql`
  - `db/06_triggers.sql`
  - `db/07_security_roles.sql`
  - `db/08a_core_seed.sql` *(dữ liệu lõi đủ demo 100%)*
  - `db/08b_extra_sample_data.sql` *(file riêng của Thành viên B)*
  - `db/09_benchmark_50k.sql` *(sinh 50.000+ dòng & benchmark Execution Plan)*
  - `db/tests/test_constraints.sql` *(file riêng của Thành viên C)*

### 4.2 Python & API Naming Conventions
- Python 3.12, PEP 8, type hints đầy đủ với Pydantic v2 schemas.
- JSON API fields dùng `snake_case` nhất quán (vd: `booking_code`, `branch_id`, `slot_ids`).
- Mọi lỗi nghiệp vụ trả JSON thống nhất: `{"error_code": "...", "message": "...", "detail": ...}`.
- Không bao giờ commit file `.env` (chỉ commit `.env.example`).

### 4.3 Git Standards
- Nhánh chính: `main` (luôn ở trạng thái chạy được, chỉ Lead merge).
- Nhánh tính năng: `feat/lead-<topic>`, `feat/c-<topic>`, `feat/b-<topic>`, `fix/<topic>`.
- Commit message chuẩn Conventional Commits: `feat(db): ...`, `feat(api): ...`, `feat(ui): ...`, `test(db): ...`, `docs: ...`.
