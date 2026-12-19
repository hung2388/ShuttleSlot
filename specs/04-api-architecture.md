# ShuttleSlot — Spec 04: FastAPI Hybrid Architecture & API Contract

> **Version:** 1.0.0  
> **Stack:** Python 3.12 + FastAPI + Uvicorn + SQLAlchemy 2.x + `pyodbc` (ODBC Driver 18) + Pydantic v2 + PyJWT + `bcrypt`  
> **Depends on:** `specs/00-constitution.md`, `specs/02-database-spec.md`, `specs/03-ui-ux-spec.md`

---

## 1. Kiến trúc Hybrid (FastAPI + SQLAlchemy/pyodbc + SQL Server)

Để tận dụng trọn vẹn sức mạnh của SQL Server cho môn Database mà code Backend vẫn gọn, sạch và dễ bảo trì:

```
Browser (HTML5 + Bootstrap 5 + Leaflet + Chart.js)
        │  Same-origin HTTP JSON (http://127.0.0.1:8000)
        ▼
FastAPI Application (uvicorn backend.app.main:app)
  ├── StaticFiles Mount (/) ──────────► frontend/*.html & assets/
  ├── Auth & RBAC Middleware ─────────► JWT Bearer Token (Customer / Staff / Manager / Admin)
  ├── Background Task (60s loop) ─────► EXEC booking.usp_ExpireUnpaidBookings
  └── API Routers (/api/*)
        ├── Simple Reads / Catalog ───► SQLAlchemy Core/ORM Parameterized Queries + Views
        └── Core Transactions & Stats ► EXEC Stored Procedures / TVF / Indexed View (NOEXPAND)
                                             │
                                             ▼
                               SQL Server Express (.\SQLEXPRESS / ShuttleSlotDB)
```

### Quy tắc kết nối SQL Server (`backend/app/db/session.py`)
- Connection String chuẩn qua `pyodbc` + `urllib.parse.quote_plus`:
  - **Mặc định (Windows Authentication trên máy hiện tại):**
    `DRIVER={ODBC Driver 18 for SQL Server};SERVER=.\SQLEXPRESS;DATABASE=ShuttleSlotDB;Trusted_Connection=yes;TrustServerCertificate=yes;`
  - **Tùy chọn Mixed Mode (qua `.env`):** Nếu `DB_TRUSTED_CONNECTION=false`, dùng `UID={DB_USER};PWD={DB_PASSWORD};`.
- Khi gọi Stored Procedure có `OUTPUT` hoặc nhiều result sets (như `usp_GetManagerAnalytics`, `usp_CreateMaintenanceAndDetectConflicts`), dùng raw DBAPI cursor từ SQLAlchemy connection (`conn.connection.cursor()`) để đọc tuần tự `cursor.nextset()` cực kỳ ổn định trên `pyodbc`.

---

## 2. Cấu trúc thư mục dự án (Repository Layout)

```text
ShuttleSlot/
├── README.md
├── .env.example
├── .gitignore
├── requirements.txt
├── specs/
│   ├── 00-constitution.md
│   ├── 01-domain-requirements.md
│   ├── 02-database-spec.md
│   ├── 03-ui-ux-spec.md
│   ├── 04-api-architecture.md
│   └── 05-team-and-git-plan.md
├── db/
│   ├── run_sql.py                        # Python runner chạy toàn bộ script theo thứ tự
│   ├── 00_create_db.sql
│   ├── 01_schemas_and_tables.sql
│   ├── 02_constraints_and_indexes.sql
│   ├── 03_functions.sql
│   ├── 04_views.sql
│   ├── 04b_views_reporting_c.sql         # [Owned by Member C]
│   ├── 05_stored_procedures.sql
│   ├── 06_triggers.sql
│   ├── 07_security_roles.sql
│   ├── 08a_core_seed.sql                 # [Owned by Lead - 100% standalone]
│   ├── 08b_extra_sample_data.sql         # [Owned by Member B]
│   ├── 09_benchmark_50k.sql
│   └── tests/
│       └── test_constraints.sql          # [Owned by Member C]
├── backend/
│   └── app/
│       ├── main.py                       # FastAPI app, lifespan (expire loop), StaticFiles
│       ├── core/
│       │   ├── config.py                 # Load .env settings
│       │   ├── security.py               # JWT encode/decode, bcrypt hash, RBAC dependencies
│       │   └── errors.py                 # Map SQL Server error 50001..50020 -> HTTP status
│       ├── db/
│       │   └── session.py                # SQLAlchemy Engine + SessionLocal + pyodbc helpers
│       ├── schemas/                      # Pydantic v2 Request/Response models
│       │   ├── auth.py
│       │   ├── branch.py
│       │   ├── booking.py
│       │   ├── pos.py
│       │   └── analytics.py
│       └── routers/
│           ├── auth.py                   # /api/auth/*
│           ├── branches.py               # /api/branches/*, /api/courts/*, /api/reviews
│           ├── bookings.py               # /api/bookings/*, /api/recurring/*
│           ├── customer.py               # /api/me/* (profile, wallet, notifications)
│           ├── staff.py                  # /api/staff/* (live board, walk-in, POS, rentals, checkout)
│           ├── manager.py                # /api/manager/* (courts, maintenance, pricing, products, vouchers, analytics)
│           ├── admin.py                  # /api/admin/* (branches, staff users, settings, audit logs)
│           └── demo.py                   # /api/demo/* (concurrency, sqli-compare, role-privacy)
├── frontend/
│   ├── assets/
│   │   ├── css/app.css
│   │   └── js/
│   │       ├── api.js                    # Fetch wrapper, JWT header, toast error handling
│   │       ├── auth.js                   # Navbar render, role guards, demo quick-login
│   │       └── utils.js                  # VND format, date helpers, status badges
│   ├── index.html                        # [Lead] Map + Quick Lookup
│   ├── booking.html                      # [Lead] 30-min Grid + Recurring + Checkout
│   ├── my-bookings.html                  # [Lead] Phone lookup + Customer bookings + Cancel/Reschedule/Review
│   ├── login.html                        # [Lead] Auth + Demo Quick Switch
│   ├── staff.html                        # [Lead] Live Board + POS + Print Invoice
│   ├── manager.html                      # [Lead] Analytics + Maintenance + Pricing Temporal + Inventory
│   ├── admin.html                        # [Lead] Branches + Staff + Audit Logs + DB Lab Demo
│   ├── pricing.html                      # [Member C] Dynamic Pricing Table + Rules
│   ├── profile.html                      # [Member C] Profile + Tier Progress + Wallet History
│   └── about.html                        # [Member C] About + Reviews Showcase
└── docs/
    └── test-cases.md                     # [Member B] Manual Test Cases & Screenshots
```

---

## 3. Bảng ánh xạ Mã lỗi SQL Server → HTTP Status (`backend/app/core/errors.py`)

| SQL Server Error Code | Mã lỗi chuẩn (`error_code`) | HTTP Status | Ý nghĩa |
|---:|---|---:|---|
| `50001` / `2601` / `2627` | `SLOT_ALREADY_BOOKED` | `409 Conflict` | Khung giờ vừa bị người khác đặt mất |
| `50002` | `BOOKING_HOLD_EXPIRED` | `409 Conflict` | Đã quá 15 phút giữ chỗ, vui lòng đặt lại |
| `50003` | `INSUFFICIENT_WALLET_BALANCE` | `400 Bad Request` | Số dư ví không đủ để thanh toán |
| `50004` | `OUTSIDE_OPERATING_HOURS` | `400 Bad Request` | Slot chọn nằm ngoài giờ hoạt động của chi nhánh |
| `50005` | `SLOT_IN_PAST` | `400 Bad Request` | Không thể đặt khung giờ trong quá khứ |
| `50006` | `PAY_LATER_NOT_ELIGIBLE` | `403 Forbidden` | Chỉ hạng Gold/Platinum trong hạn mức mới được Play-Now-Pay-Later |
| `50007` | `CASH_REQUIRES_STAFF` | `403 Forbidden` | Thanh toán tiền mặt chỉ áp dụng tại quầy bởi nhân viên |
| `50008` | `INVALID_VOUCHER` | `400 Bad Request` | Mã giảm giá không hợp lệ, hết hạn hoặc hết lượt dùng |
| `50009` | `COURT_UNDER_MAINTENANCE` | `409 Conflict` | Sân đang có lịch bảo trì trong khung giờ này |
| `50010` | `INSUFFICIENT_STOCK` | `409 Conflict` | Không đủ số lượng tồn kho POS |
| `50011` | `CANNOT_HARD_DELETE` | `409 Conflict` | Không thể xóa cứng dữ liệu đã có giao dịch; hãy dùng Soft Delete |
| `50012` | `UNRETURNED_RENTALS` | `409 Conflict` | Khách chưa trả hết dụng cụ thuê, chưa thể hoàn tất hóa đơn |
| `50013` | `CANCEL_OR_RESCHEDULE_NOT_ALLOWED` | `400 Bad Request` | Trạng thái đơn hiện tại không cho phép hủy hoặc đổi lịch |
| `229` | `DB_PERMISSION_DENIED` | `403 Forbidden` | Bị từ chối quyền trực tiếp bởi SQL Server (`DENY`) |

---

## 4. Hợp đồng RESTful API (Complete Endpoint Specification)

### 4.1 Authentication (`/api/auth`)
| Method | Endpoint | Role | Mô tả & SQL Mapping |
|---|---|---|---|
| `POST` | `/api/auth/register` | Public | Đăng ký tài khoản Customer (`INSERT customer.Customers`, `TierID=1`, hash `bcrypt`) |
| `POST` | `/api/auth/login` | Public | Đăng nhập bằng `identifier` (SĐT/Email cho Customer hoặc Username cho Staff/Manager/Admin) + `password` → trả JWT + user profile |
| `GET` | `/api/auth/demo-accounts` | Public | Trả danh sách tài khoản demo (ẩn password) cho nút 1-click Login lúc bảo vệ |

### 4.2 Public Branches, Courts, Availability & Reviews (`/api/branches`, `/api/reviews`)
| Method | Endpoint | Role | Mô tả & SQL Mapping |
|---|---|---|---|
| `GET` | `/api/branches` | Public | Danh sách 3 chi nhánh kèm tọa độ Map, giờ mở cửa & rating (`org.Branches` + `analytics.vw_BranchRatings`) |
| `GET` | `/api/branches/{branch_id}/pricing` | Public | Ma trận bảng giá hiện hành của chi nhánh (`org.PricingRules`) |
| `GET` | `/api/branches/{branch_id}/grid?play_date=YYYY-MM-DD` | Public | Gọi `booking.usp_ExpireUnpaidBookings`, sau đó trả về danh sách Sân + Slots + Trạng thái (`Available`/`Held`/`Booked`/`Maintenance`/`Past`) + giá từng slot (`org.fn_GetSlotUnitPrice` & `analytics.vw_DailyCourtSchedule`) |
| `GET` | `/api/branches/{branch_id}/available-slots?play_date=...` | Public | Gọi trực tiếp Inline TVF `booking.fn_GetAvailableSlots` (dùng **`EXCEPT`**) |
| `GET` | `/api/courts/common-free-slots?court1_id=...&court2_id=...&play_date=...` | Public | Gọi trực tiếp Inline TVF `booking.fn_GetCommonFreeSlots` (dùng **`INTERSECT`**) |
| `GET` | `/api/reviews?branch_id=...` | Public | Danh sách đánh giá sân mới nhất (`customer.Reviews`) |

### 4.3 Bookings, Recurring & Lookup (`/api/bookings`, `/api/recurring`)
| Method | Endpoint | Role | Mô tả & SQL Mapping |
|---|---|---|---|
| `POST` | `/api/bookings/quote` | Public / Customer | Tính thử giá chi tiết live cho Bước 2 Checkout (Tổng gốc, Giảm thành viên, Kiểm tra & tính Giảm Voucher, Tổng phải trả — không ghi DB) |
| `POST` | `/api/bookings` | Public / Customer | Đặt 1 hoặc nhiều slot/sân (`EXEC booking.usp_CreateBooking`). Trả `booking_id`, `booking_code`, `invoice`, `hold_expires_at` |
| `POST` | `/api/bookings/{booking_id}/confirm-payment` | Public / Customer | Xác nhận thanh toán VietQR mô phỏng hoặc Ví (`EXEC booking.usp_ConfirmBookingPayment`) |
| `GET` | `/api/bookings/lookup?phone=09...` | Public | Guest tra cứu nhanh danh sách đơn & hóa đơn chỉ bằng **Số điện thoại** (`IX_Bookings_GuestPhone`) |
| `GET` | `/api/bookings/{booking_id}` | Owner / Guest(phone) / Staff+ | Chi tiết vé, các slot, hóa đơn, POS, thuê vợt & chính sách hoàn tiền dự kiến |
| `POST` | `/api/bookings/{booking_id}/cancel` | Owner / Guest(phone) / Staff+ | Hủy đơn & hoàn tiền tự động (`EXEC booking.usp_CancelBooking`) |
| `POST` | `/api/bookings/{booking_id}/reschedule` | Owner / Staff+ | Đổi sân/đổi giờ trong 1 Transaction (`EXEC booking.usp_RescheduleBooking`) |
| `POST` | `/api/bookings/{booking_id}/accept-reassignment` | Owner / Staff+ | Khách chọn sân thay thế khi bị ảnh hưởng bảo trì (`EXEC booking.usp_ReassignCourtForMaintenance`) |
| `POST` | `/api/recurring/preview` | Public / Customer | Gọi `booking.fn_ExpandRecurringDates` kiểm tra ngày hợp lệ vs ngày trùng + báo tổng tiền giảm 5% |
| `POST` | `/api/recurring` | Public / Customer | Tạo lịch cố định bỏ qua ngày trùng (`EXEC booking.usp_CreateRecurringBooking`) |

### 4.4 Customer Profile, Wallet, Reviews & Notifications (`/api/me`)
| Method | Endpoint | Role | Mô tả & SQL Mapping |
|---|---|---|---|
| `GET` | `/api/me/profile` | Customer | Thông tin khách, hạng `MembershipTiers`, tiến độ lên hạng, `WalletBalance`, `LoyaltyPoints` |
| `PATCH` | `/api/me/profile` | Customer | Cập nhật Họ tên / Email / Đổi mật khẩu |
| `GET` | `/api/me/bookings` | Customer | Danh sách đơn của khách hiện tại (kèm phân tab theo trạng thái) |
| `GET` | `/api/me/wallet` | Customer | Số dư ví & lịch sử `customer.WalletTransactions` |
| `POST` | `/api/me/wallet/topup` | Customer | Nạp tiền mô phỏng vào Ví (`EXEC customer.usp_TopUpWallet`) |
| `POST` | `/api/me/reviews` | Customer | Gửi đánh giá 1–5 sao cho booking `Completed` (`INSERT customer.Reviews`) |
| `GET` | `/api/me/notifications` | Customer | Lấy thông báo & số chưa đọc (`customer.Notifications`) |
| `PATCH` | `/api/me/notifications/{id}/read` | Customer | Đánh dấu đã đọc thông báo |

### 4.5 Staff POS & Counter Operations (`/api/staff`)
| Method | Endpoint | Role | Mô tả & SQL Mapping |
|---|---|---|---|
| `GET` | `/api/staff/live-board?play_date=...&search=...` | Staff, Manager | Bảng trạng thái đơn & sân trong ngày thuộc `BranchID` của Staff |
| `POST` | `/api/staff/walkin-booking` | Staff, Manager | Tạo đơn vãng lai + thu tiền mặt 100% trước khi chơi (`usp_CreateBooking` + `usp_ConfirmBookingPayment`) |
| `POST` | `/api/staff/bookings/{booking_id}/checkin` | Staff, Manager | Chuyển `Confirmed` → `CheckedIn` |
| `GET` | `/api/staff/products` | Staff, Manager | Danh sách nước/cầu/dụng cụ thuê + tồn kho của chi nhánh |
| `POST` | `/api/staff/invoices/{invoice_id}/items` | Staff, Manager | Thêm sản phẩm POS (`INSERT pos.InvoiceProductItems` → Trigger tự kiểm tra & trừ kho + cập nhật hóa đơn) |
| `POST` | `/api/staff/invoices/{invoice_id}/rentals` | Staff, Manager | Cho thuê vợt/giày (`INSERT pos.EquipmentRentals` → Trigger trừ kho dụng cụ) |
| `PATCH` | `/api/staff/rentals/{rental_id}/return` | Staff, Manager | Đánh dấu `Returned` hoặc `Damaged` + `damage_fee` (Trigger cộng lại kho & tính tiền) |
| `POST` | `/api/staff/bookings/{booking_id}/checkout` | Staff, Manager | Thu phần còn thiếu (POS/Rental/PayLater) & hoàn tất đơn (`EXEC pos.usp_CheckoutAndCompleteBooking`) |
| `POST` | `/api/staff/customers/{customer_id}/topup` | Staff, Manager | Staff nạp tiền vào Ví cho khách tại quầy (`EXEC customer.usp_TopUpWallet`) |

### 4.6 Manager Analytics & Operations (`/api/manager`)
| Method | Endpoint | Role | Mô tả & SQL Mapping |
|---|---|---|---|
| `GET` | `/api/manager/analytics?branch_id=...&from_date=...&to_date=...` | Manager | Gọi `EXEC analytics.usp_GetManagerAnalytics` + đọc `analytics.vw_BranchDailyRevenue_Indexed WITH (NOEXPAND)` + `analytics.vw_UnifiedCashflow` |
| `POST` / `PATCH` / `DELETE` | `/api/manager/courts` | Manager | Thêm/sửa sân; `DELETE` thực hiện Soft Delete (`IsDeleted = 1`) |
| `POST` | `/api/manager/maintenance` | Manager | Gọi `EXEC org.usp_CreateMaintenanceAndDetectConflicts` trả về trạng thái & danh sách đơn trùng + sân thay thế |
| `GET` / `PUT` | `/api/manager/pricing` | Manager | Xem/cập nhật `org.PricingRules` (tự động ghi Temporal History & AuditLog via Trigger) |
| `GET` | `/api/manager/pricing/history?as_of=YYYY-MM-DDTHH:MM:SS` | Manager | Truy vấn bảng **Temporal `org.PricingRules FOR SYSTEM_TIME AS OF @as_of`**! |
| `POST` / `PATCH` | `/api/manager/products` | Manager | Thêm/cập nhật giá & nhập thêm tồn kho POS |
| `GET` / `POST` / `PATCH` | `/api/manager/vouchers` | Manager | Quản lý mã khuyến mãi `booking.Vouchers` |

### 4.7 System Admin & DB Lab Demo (`/api/admin`, `/api/demo`)
| Method | Endpoint | Role | Mô tả & SQL Mapping |
|---|---|---|---|
| `GET` / `POST` / `PATCH` | `/api/admin/branches` | Admin | Quản lý chi nhánh & tọa độ bản đồ |
| `GET` / `POST` / `PATCH` | `/api/admin/staff-users` | Admin | Quản lý tài khoản Staff/Manager & Role |
| `GET` / `PUT` | `/api/admin/settings` | Admin | Quản lý `org.SystemSettings` & `org.Holidays` |
| `GET` | `/api/admin/audit-logs` | Admin | Đọc `audit.AuditLogs` (tuyệt đối không có PII khách) |
| `POST` | `/api/demo/concurrency-test` | Admin, Manager | Bắn 2 thread đồng thời gọi `booking.usp_CreateBooking` vào cùng 1 `(CourtID, PlayDate, SlotID)` → trả kết quả 1 thành công / 1 lỗi `SLOT_ALREADY_BOOKED` + thời gian ms |
| `GET` | `/api/demo/sqli-compare?keyword=...` | Admin, Manager | Chạy read-only trên `org.Courts` so sánh **Vulnerable string concat** (cố tình chạy trong transaction `ROLLBACK` chỉ cho phép `SELECT`!) vs **Parameterized Query**, trả kèm câu SQL & kết quả 2 bên |
| `GET` | `/api/demo/role-privacy-proof` | Admin, Manager | Chạy `EXECUTE AS USER = 'user_sys_admin_demo'` thử truy vấn `org.Branches` (OK) vs `customer.Customers` (DENIED) và `booking.Bookings.GuestPhone` (DENIED) → trả nguyên kết quả thật từ SQL Server Engine! |

---

## 5. Yêu cầu bảo mật tối thiểu trên tầng API
- Mật khẩu băm bằng `bcrypt` (12 rounds), không bao giờ trả `PasswordHash` ra JSON.
- JWT hết hạn sau 12 giờ, ký bằng `HS256` từ `SECRET_KEY` trong `.env`.
- Endpoint `/api/admin/*` kiểm tra cứng `Role == 'Admin'` và **tuyệt đối không có bất kỳ endpoint nào trả dữ liệu từ schema `customer` cho `Admin`**.
- Endpoint `/api/demo/sqli-compare` chỉ dùng 1 kết nối read-only hoặc `ROLLBACK` ngay lập tức và lọc chặn mọi từ khóa DDL/DML (`DROP`, `DELETE`, `UPDATE`, `INSERT`, `ALTER`, `EXEC`, `;`) để đảm bảo chỉ minh họa `OR 1=1` an toàn tuyệt đối khi demo!
