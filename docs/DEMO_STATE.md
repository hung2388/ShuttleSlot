# ShuttleSlot — Demo State & Test Cheat-Sheet

> **Trạng thái hiện tại (Local — chưa push):**  
> - **Branch local:** `demo` (`ae33731` — đã merge đủ Lead + Thành viên C + Thành viên B + tích hợp Welcome Page)  
> - **Server đang chạy:** `http://127.0.0.1:8000` (`uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload`)  
> - **Database:** `.\SQLEXPRESS` / `ShuttleSlotDB` (Windows Auth, ODBC Driver 18, đã rebuild `--with-team`)  
> - **Cổng kiểm định:** `G1`–`G4` PASS (18 DB + 7 API + UI Smoke) + `tests/test_reports_c.py` 7/7 PASS

---

## 1. Tất cả URL Giao diện Web (10 Trang + API Docs)

### Trang Public / Khách hàng (Không bắt buộc đăng nhập)
| Trang | URL | Chức năng chính để test |
|---|---|---|
| **Trang chào mừng (Flagship)** | http://127.0.0.1:8000/ (→ `/welcome/`) | Landing page 17 cảnh giới thiệu chuỗi cơ sở, live data cầu nối API `/api/branches` & `/api/reviews`, CTA vào đặt sân |
| **Bản đồ & Trang chủ** | http://127.0.0.1:8000/index.html | Bản đồ Esri 3 chi nhánh (2 HN + 1 HCM), lọc thành phố, tra cứu đơn nhanh bằng SĐT |
| **Đặt sân & Đặt định kỳ** | http://127.0.0.1:8000/booking.html | Lưới ma trận 30p, Checkout 3 bước + áp Voucher live (`/quote`), VietQR 15:00, Ví, PayLater, Recurring (-5%) |
| **Tra cứu & Lịch đặt** | http://127.0.0.1:8000/my-bookings.html | Tra cứu đơn theo SĐT (Guest) hoặc tài khoản, **Modal hủy đơn riêng** (`/cancel-preview`), đánh giá sân |
| **Bảng giá động** *(C)* | http://127.0.0.1:8000/pricing.html | Xem bảng giá theo chi nhánh / loại sân / ngày thường-cuối tuần-lễ / khung giờ |
| **Giới thiệu & Đánh giá** *(C)* | http://127.0.0.1:8000/about.html | Giới thiệu 3 chi nhánh, danh mục sân & tiện ích, danh sách đánh giá khách hàng |
| **Đăng nhập / Đăng ký** | http://127.0.0.1:8000/login.html | Đăng nhập / Đăng ký Customer + **1-click chuyển nhanh tài khoản Demo** |

### Trang theo Vai trò (Cần đăng nhập)
| Trang | URL | Vai trò | Chức năng chính để test |
|---|---|---|---|
| **Hồ sơ & Ví** *(C)* | http://127.0.0.1:8000/profile.html | `Customer` | Thông tin cá nhân, tiến độ hạng thành viên, số dư & lịch sử Ví, nạp tiền mô phỏng |
| **Quầy Lễ Tân & POS** | http://127.0.0.1:8000/staff.html | `Staff` / `Manager` | Walk-in lưới mini (chọn sân + giờ), Check-in, POS trừ tồn kho, Thuê/trả vợt, Chốt bill ở cuối & **In hóa đơn K80** |
| **Quản lý & Analytics** | http://127.0.0.1:8000/manager.html | `Manager` | KPI + Indexed View Chart, Mean/Median/Mode/`VAR`/`STDEV`, Window Ranking, Bảo trì đổi sân, Sửa giá trực tiếp + Temporal `AS OF`, Nhân sự chi nhánh |
| **Admin & DB Lab Demo** | http://127.0.0.1:8000/admin.html | `Admin` | **N-Bot `@@SPID` Concurrency**, **SQLi Sandbox**, **Role Privacy `DENY` PII (`229`)**, RBAC `StaffUsers`, Chi nhánh, Audit Logs phi-PII |

### Backend & API Docs
| Mục | URL |
|---|---|
| **Swagger UI (Interactive API)** | http://127.0.0.1:8000/docs |
| **ReDoc** | http://127.0.0.1:8000/redoc |
| **Health Check** | http://127.0.0.1:8000/api/health |

---

## 2. Tài khoản Demo Test (Mật khẩu chung: `Password123!`)

### Nhân sự nội bộ (`org.StaffUsers`)
| Username | Role | Chi nhánh (`BranchID`) |
|---|---|---|
| `admin` | `Admin` | Toàn hệ thống *(bị SQL Server `DENY` PII khách)* |
| `manager_hn1` | `Manager` | `1` — HN Bách Khoa (`HN-HBT`) |
| `manager_hcm` | `Manager` | `3` — HCM Quận 7 (`HCM-Q7`) |
| `staff_hn1` | `Staff` | `1` — HN Bách Khoa (`HN-HBT`) |
| `staff_hn2` | `Staff` | `2` — HN Cầu Giấy (`HN-CG`) |
| `staff_hcm` | `Staff` | `3` — HCM Quận 7 (`HCM-Q7`) |

### Khách hàng (`customer.Customers`)
| CustomerID | SĐT đăng nhập | Hạng (`TierID`) | Đặc quyền / Ghi chú |
|---:|---|---|---|
| 1 | `0901000001` | `Bronze` (1) | Test đặt thường, Ví, Voucher |
| 2 | `0901000002` | `Silver` (2) | Giảm 5% tiền sân |
| 3 | `0901000003` | `Gold` (3) | Giảm 10% + **Play-Now-Pay-Later** (tối đa 2 đơn) |
| 4 | `0901000004` | `Platinum` (4) | Giảm 15% + **Play-Now-Pay-Later** (tối đa 5 đơn) |
| 5 | `0901000005` | `Bronze` (1) | Tài khoản phụ test tích điểm / nâng hạng |

---

## 3. Chi nhánh & Mã Voucher Test

### 3 Chi nhánh (`org.Branches`)
- `BranchID = 1`: `HN-HBT` — Hà Nội (Bách Khoa, 8 sân)
- `BranchID = 2`: `HN-CG` — Hà Nội (Cầu Giấy, 6 sân)
- `BranchID = 3`: `HCM-Q7` — TP. Hồ Chí Minh (Phú Mỹ Hưng, 6 sân)

### Mã Voucher có sẵn trong core seed (`booking.Vouchers`)
| VoucherCode | Loại | Giá trị | Đơn tối thiểu | Mục đích test |
|---|---|---:|---:|---|
| `WELCOME20` | Percent | 20% | 100.000đ | Happy path giảm % có trần |
| `SHUTTLE30K` | Fixed | 30.000đ | 150.000đ | Happy path giảm cố định |
| `VIP15` | Percent | 15% | 200.000đ | Đơn sân VIP giá trị cao |
| `STUDENT10` | Percent | 10% | 80.000đ | Từ `08b_extra_sample_data.sql` |
| `EXPIRED10` | Percent | 10% | 0đ | Test lỗi voucher hết hạn (`400 INVALID_VOUCHER`) |

*(Đã merge `db/08b_extra_sample_data.sql` của Thành viên B — DB đã có sẵn các mã QA: `QA_PCT15`, `QA_FIX20K`, `QA_CAP_TEST`, `QA_MIN500K`, `QA_ONCE_ONLY`, `QA_EXPIRED`, `QA_NOT_YET`, `QA_QUOTA_0` và kho POS riêng cho cả 3 chi nhánh.)*

---

## 4. Lệnh Terminal hay dùng khi Test & Bảo vệ

```powershell
# Bật web server (nếu chưa chạy)
.\.venv\Scripts\uvicorn.exe backend.app.main:app --host 127.0.0.1 --port 8000 --reload

# Rebuild DB sạch + chạy full 4 Hard Harness Gates (G1 -> G4)
.\.venv\Scripts\python.exe scripts/verify_gates.py --with-team

# Chạy riêng bộ test API & Report Views của Thành viên C
.\.venv\Scripts\python.exe -m pytest tests/test_reports_c.py -v

# Chạy 10 câu truy vấn phân tích báo cáo (UTF-8)
sqlcmd -S ".\SQLEXPRESS" -E -C -d ShuttleSlotDB -b -f 65001 -i "db\10_queries_report_c.sql"

# Chạy Benchmark 50.000 dòng (chụp STATISTICS IO & Execution Plan trong SSMS)
# Mở file db/09_benchmark_50k.sql trong SSMS -> bật Ctrl+M -> Execute
```

---

## 5. Checklist Trạng thái Nhóm (Hiện tại)
- **Lead:** Core DB (`00`–`08a`, `09`), FastAPI Core, Hard Harness (`G1`–`G4`), Esri Map fix — **Xong**.
- **Thành viên C (PR #1 đã merge vào `demo`):** 5 Views, 10 Queries, `test_constraints.sql`, `reports_c.py`, `test_reports_c.py`, ERD 27 bảng, toàn bộ 3 trang phụ + nâng cấp UI v2 — **Xong & PASS 100%**.
- **Thành viên B (`feat/db-pos-branch-inventory-qa-vouchers`):** Đã sửa xong `db/08b_extra_sample_data.sql`, thêm `TC-13`..`TC-26` vào `docs/test-cases.md` và **đã merge vào `demo` (`ae33731`) — G1..G4 PASS 100%** (chỉ còn đánh dấu checkbox & ảnh `docs/screenshots/` nếu cần).
