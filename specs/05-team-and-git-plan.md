# ShuttleSlot — Spec 05: Team Allocation & Git Parallel Workflow (v2.0)

> **Version:** 2.0.0 (Rebalanced Co-Developer Split)  
> **Team Size:** 3 thành viên (Lead + Thành viên C + Thành viên B)  
> **Target Milestone:** Hoàn thiện bản Core & tích hợp trước **Chủ nhật, 20/12/2026**  
> **Objective:** Phân chia công việc rõ ràng theo từng module độc lập giúp 3 thành viên làm việc song song không xung đột merge, đồng bộ tiến độ trên GitHub (Branch + PR) và nắm vững phần thuyết trình của mình khi bảo vệ.

---

## 1. Phân công theo Module Độc lập (Parallel Module Allocation v2)

| Thành viên | Tỷ trọng | Vai trò chính thức trên Báo cáo / Slide | Phạm vi phụ trách chính |
|---|---:|---|---|
| **Lead (Thành viên A)** | **~60–65%** | Database Architect, Core Backend & Core Frontend Lead | Kiến trúc CSDL lõi (`00`–`08a`, `09`), FastAPI Core Routers, 7 trang UI lõi (`index`, `booking`, `my-bookings`, `login`, `staff`, `manager`, `admin` + DB Lab Demo), Hard Harness (`G1`–`G4`), Review & Merge PR |
| **Thành viên C** | **~28–32%** | Analytics Views, QA Verification, Reporting API & Customer UI Co-Developer | 5 Views báo cáo (`04b_views_reporting_c.sql`), 8–10 truy vấn phân tích (`10_queries_report_c.sql`), Bộ script kiểm thử ràng buộc & rollback (`db/tests/test_constraints.sql`), Router báo cáo độc lập (`backend/app/routers/reports_c.py`), 3 trang UI khách hàng (`pricing.html`, `profile.html`, `about.html`), Tài liệu ERD & Slide nghiệp vụ |
| **Thành viên B** | **~7–10%** | Sample Data, Manual QA & Documentation | Dữ liệu mẫu mở rộng (`08b_extra_sample_data.sql`), Bộ Test Case kiểm thử chức năng & ảnh chụp minh chứng (`docs/test-cases.md`), phần Mở đầu & Hướng dẫn cài đặt báo cáo |

---

## 2. Ma trận Sở hữu File (Zero-Conflict File Ownership)

> **Quy tắc phối hợp:** Mỗi file có 1 người phụ trách chính để tránh merge conflict. Các thành viên tạo Pull Request chứa đúng các file thuộc phân hệ của mình.

| Đường dẫn File | Người phụ trách | Branch quy định |
|---|---|---|
| `db/00_*.sql` → `db/08a_core_seed.sql`, `db/09_benchmark_50k.sql`, `db/run_sql.py` | **Lead** | `demo` / `main` |
| `backend/app/**` (trừ `reports_c.py`) | **Lead** | `demo` / `main` |
| `frontend/assets/**`, `index.html`, `booking.html`, `my-bookings.html`, `login.html`, `staff.html`, `manager.html`, `admin.html` | **Lead** | `demo` / `main` |
| `db/04b_views_reporting_c.sql` *(5 Views báo cáo)* | **Thành viên C** | `feat/c-reporting-views` |
| `db/10_queries_report_c.sql` *(8–10 câu SQL phân tích)* | **Thành viên C** | `feat/c-reporting-views` |
| `db/tests/test_constraints.sql` *(TC kiểm thử ràng buộc & rollback)* | **Thành viên C** | `feat/c-constraint-tests` |
| `backend/app/routers/reports_c.py` *(4 GET endpoints đọc từ 5 Views)* | **Thành viên C** | `feat/c-reports-api` |
| `frontend/pricing.html`, `profile.html`, `about.html` | **Thành viên C** | `feat/c-secondary-pages` |
| `docs/ERD_and_Relational_Schema.md` | **Thành viên C** | `docs/c-erd-and-slides` |
| `db/08b_extra_sample_data.sql` | **Thành viên B** | `feat/b-extra-seed-data` |
| `docs/test-cases.md` + `docs/screenshots/*` | **Thành viên B** | `feat/b-manual-qa-docs` |
| `README.md` (bổ sung Hướng dẫn cài đặt chi tiết) | **Thành viên B** | `docs/b-setup-guide` |

---

## 3. Quy trình Git & Pull Request

### Gói PR của Thành viên C (4 PR sạch)
1. **PR #1 (`feat/c-reporting-views`):**
   - Hoàn thiện `db/04b_views_reporting_c.sql` với **5 Views**: `vw_BranchCourtCatalog`, `vw_CustomerBookingHistory`, `vw_LowStockAlert`, **`vw_TopSellingProducts`** (`GROUP BY` + `HAVING`), và **`vw_VoucherEffectiveness`** (tỷ lệ dùng & tổng giảm giá từng mã).
   - Tạo `db/10_queries_report_c.sql` gồm **8–10 câu truy vấn phân tích** (dùng `JOIN`, `GROUP BY/HAVING`, `Subquery/NOT EXISTS`, `CASE`, `DateTime`) để đưa vào báo cáo.
2. **PR #2 (`feat/c-constraint-tests`):** Mở rộng `db/tests/test_constraints.sql` thành bộ `TC1..TC8` kiểm chứng `CHECK`, `UNIQUE`, `FK`, Filtered Unique Index `UX_BookingSlots_NoDoubleBook`, Trigger trừ kho POS (`50010`), Trigger chặn xóa cứng (`50011`) và Transaction Rollback.
3. **PR #3 (`feat/c-reports-api`):** Tạo `backend/app/routers/reports_c.py` cung cấp 4 endpoint đọc sạch: `GET /api/reports/court-catalog`, `/api/reports/top-products`, `/api/reports/voucher-stats`, `/api/reports/low-stock` (Lead đăng ký vào `main.py` khi merge).
4. **PR #4 (`feat/c-secondary-pages`):** Xây dựng 3 trang `frontend/pricing.html`, `frontend/profile.html`, `frontend/about.html` + cập nhật `docs/ERD_and_Relational_Schema.md` cho mô hình 6 Schema / 27 bảng.

### Gói PR của Thành viên B (Giữ nguyên — 2–3 PR)
1. **PR #1 (`feat/b-extra-seed-data`):** Mở rộng dữ liệu mẫu sản phẩm POS & Voucher trong `db/08b_extra_sample_data.sql`.
2. **PR #2 (`feat/b-manual-qa-docs`):** Thực hiện kiểm thử 12 kịch bản trong `docs/test-cases.md` + chụp ảnh màn hình lưu vào `docs/screenshots/`.
3. **PR #3 (`docs/b-setup-guide`):** Bổ sung hướng dẫn cài đặt từng bước trong báo cáo / `README.md`.

---

## 4. Hướng dẫn chuẩn bị Thuyết trình & Bảo vệ (Defense Guide)

- **Thành viên B:** Trình bày quy trình chuẩn bị dữ liệu mẫu chuẩn khóa ngoại & ràng buộc (`db/08b_extra_sample_data.sql`) cùng kết quả kiểm thử toàn trình (`docs/test-cases.md`).
- **Thành viên C:** Trình bày 5 View báo cáo & 10 truy vấn phân tích (`JOIN`, `GROUP BY/HAVING`, `NOT EXISTS`, `STRING_AGG`), bộ script kiểm chứng ràng buộc/rollback (`test_constraints.sql`), 4 API báo cáo (`reports_c.py`) và 3 trang giao diện khách hàng (`pricing`, `profile`, `about`).
- **Lead:** Trình bày kiến trúc 6 Schema / 27 bảng, chuẩn hóa 1NF–3NF, ánh xạ 12 chủ đề giáo trình DB và demo trực tiếp các tính năng lõi (N-Bot `@@SPID` Concurrency, SQL Injection Sandbox, SQL Server Role `DENY` PII, Indexed View `WITH (NOEXPAND)`, Temporal Table `AS OF`, Window Functions & Benchmark 50.000 dòng).
