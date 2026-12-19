# ShuttleSlot — Spec 05: Team Allocation & Git Parallel Workflow

> **Version:** 1.0.0  
> **Team Size:** 3 thành viên (Lead + Thành viên C + Thành viên B)  
> **Target Milestone:** Hoàn thiện bản Core & tích hợp trước **Chủ nhật, 20/12/2026**  
> **Objective:** Phân chia công việc rõ ràng theo từng module độc lập giúp 3 thành viên làm việc song song không xung đột merge, đồng bộ tiến độ trên GitHub (Branch + PR) và nắm vững phần thuyết trình của mình khi bảo vệ.

---

## 1. Phân công theo Module Độc lập (Parallel Module Allocation)

| Thành viên | Vai trò chính thức trên Báo cáo / Slide | Phạm vi phụ trách chính | Mức độ độc lập |
|---|---|---|---|
| **Lead (Thành viên A)** | Database Architect, Core Backend & Core Frontend Lead | Kiến trúc CSDL lõi (`00`–`08a`, `09`), toàn bộ FastAPI Backend, 7 trang UI lõi (`index`, `booking`, `my-bookings`, `login`, `staff`, `manager`, `admin` + DB Lab Demo), Review & Merge PR | Nhánh `main` / `demo` |
| **Thành viên C** | Reporting Views, Constraint QA & Customer UI Developer | 3 Views báo cáo (`04b_views_reporting_c.sql`), Script kiểm thử ràng buộc (`db/tests/test_constraints.sql`), 3 trang giao diện khách hàng (`pricing.html`, `profile.html`, `about.html`), hoàn thiện sơ đồ ERD/Use Case & Slide nghiệp vụ | Độc lập hoàn toàn (file riêng) |
| **Thành viên B** | Sample Data, Manual QA & Documentation | Dữ liệu mẫu mở rộng (`08b_extra_sample_data.sql`), Bộ Test Case kiểm thử chức năng & ảnh chụp minh chứng (`docs/test-cases.md`), phần Mở đầu & Hướng dẫn cài đặt báo cáo | Độc lập hoàn toàn (file riêng) |

---

## 2. Ma trận Sở hữu File (Zero-Conflict File Ownership)

> **Quy tắc phối hợp:** Mỗi file có 1 người phụ trách chính để tránh merge conflict. Các thành viên tạo Pull Request chứa đúng các file thuộc phân hệ của mình.

| Đường dẫn File | Người phụ trách | Branch quy định |
|---|---|---|
| `db/00_*.sql` → `db/08a_core_seed.sql`, `db/09_benchmark_50k.sql`, `db/run_sql.py` | **Lead** | `main` / `demo` |
| `backend/**` (toàn bộ FastAPI) | **Lead** | `main` / `demo` |
| `frontend/assets/**`, `index.html`, `booking.html`, `my-bookings.html`, `login.html`, `staff.html`, `manager.html`, `admin.html` | **Lead** | `main` / `demo` |
| `db/04b_views_reporting_c.sql` | **Thành viên C** | `feat/c-reporting-views` |
| `db/tests/test_constraints.sql` | **Thành viên C** | `feat/c-constraint-tests` |
| `frontend/pricing.html`, `profile.html`, `about.html` | **Thành viên C** | `feat/c-secondary-pages` |
| `db/08b_extra_sample_data.sql` | **Thành viên B** | `feat/b-extra-seed-data` |
| `docs/test-cases.md` + `docs/screenshots/*` | **Thành viên B** | `feat/b-manual-qa-docs` |
| `README.md` (bổ sung Hướng dẫn cài đặt chi tiết) | **Thành viên B** | `docs/b-setup-guide` |

---

## 3. Quy trình Git & Pull Request

### Gói PR của Thành viên C
1. **PR #1 (`feat/c-reporting-views`):** Hoàn thiện `db/04b_views_reporting_c.sql` (3 View: `vw_BranchCourtCatalog`, `vw_CustomerBookingHistory`, `vw_LowStockAlert`).
2. **PR #2 (`feat/c-constraint-tests`):** Mở rộng `db/tests/test_constraints.sql` (các test `BEGIN TRY ... CATCH` kiểm chứng `CHECK`, `UNIQUE`, `FK`, Filtered Unique Index và Trigger).
3. **PR #3 (`feat/c-secondary-pages`):** Xây dựng `frontend/pricing.html`, `frontend/profile.html`, `frontend/about.html` dựa trên hệ thống CSS/JS và API có sẵn.

### Gói PR của Thành viên B
1. **PR #1 (`feat/b-extra-seed-data`):** Mở rộng bộ dữ liệu mẫu sản phẩm POS & Voucher trong `db/08b_extra_sample_data.sql`, kiểm tra chạy sạch trong SSMS.
2. **PR #2 (`feat/b-manual-qa-docs`):** Thực hiện kiểm thử 12 kịch bản trong `docs/test-cases.md`, ghi nhận kết quả và đính kèm ảnh chụp màn hình vào `docs/screenshots/`.
3. **PR #3 (`docs/b-setup-guide`):** Bổ sung hướng dẫn cài đặt & khởi chạy từng bước trong `README.md` / báo cáo.

### Lệnh Git tiêu chuẩn cho thành viên
```powershell
# 1. Cập nhật code mới nhất từ nhánh demo
git checkout demo
git pull origin demo

# 2. Tạo nhánh tính năng riêng
git checkout -b feat/<ten-task>

# 3. Kiểm tra, commit và đẩy lên GitHub mở Pull Request
git status
git add <file-cua-ban>
git commit -m "feat(db): mo ta ngan gon cong viec"
git push -u origin feat/<ten-task>
```

---

## 4. Hướng dẫn chuẩn bị Thuyết trình & Bảo vệ (Defense Guide)

- **Thành viên B:** Trình bày quy trình chuẩn bị dữ liệu mẫu chuẩn khóa ngoại & ràng buộc (`db/08b_extra_sample_data.sql`) cùng kết quả kiểm thử toàn trình (`docs/test-cases.md`).
- **Thành viên C:** Trình bày thiết kế 3 View báo cáo (`JOIN`, `GROUP BY`, `STRING_AGG`), kết quả chạy script kiểm chứng ràng buộc (`db/tests/test_constraints.sql`) và luồng kết nối API của 3 trang giao diện khách hàng.
- **Lead:** Trình bày kiến trúc 6 Schema / 27 bảng, chuẩn hóa 1NF–3NF, ánh xạ 12 chủ đề giáo trình DB và demo trực tiếp các tính năng lõi (Concurrency, SQL Injection Sandbox, SQL Server Role `DENY` PII, Indexed View `WITH (NOEXPAND)`, Temporal Table `AS OF`, Window Functions & Benchmark 50.000 dòng).
