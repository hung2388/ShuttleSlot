# ShuttleSlot — Badminton Court Booking & Management System

Hệ thống đặt sân cầu lông đa chi nhánh & quản lý vận hành sân (POS, bảng giá động, lịch định kỳ, ví nội bộ, hạng thành viên, phân tích doanh thu SQL Server), xây dựng theo chuẩn **Spec-Driven Development (SDD)** cho môn học Cơ sở dữ liệu.

## Tech Stack
- **Database:** Microsoft SQL Server 2022 / 2025 Express (`.\SQLEXPRESS`, `ShuttleSlotDB`)
- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2.x, `pyodbc` (ODBC Driver 18), PyJWT, `bcrypt`
- **Frontend:** HTML5, CSS3, Vanilla JS, Bootstrap 5.3, Leaflet.js (OpenStreetMap), Chart.js

## Khởi chạy nhanh (3 bước)

```powershell
# 1. Cài đặt môi trường ảo (nếu chưa có)
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 2. Dựng lại toàn bộ CSDL & chạy 4 Hard Harness Gates (G1 -> G4)
.\.venv\Scripts\python.exe scripts/verify_gates.py --with-team

# 3. Chạy Web Server (Frontend + Backend cùng origin http://127.0.0.1:8000)
.\.venv\Scripts\uvicorn.exe backend.app.main:app --reload
```

Mở trình duyệt tại: **http://127.0.0.1:8000** (Swagger API Docs: **http://127.0.0.1:8000/docs**).

## Tài khoản Demo nhanh (Mật khẩu chung: `Password123!`)
- **Khách Bronze:** `0901000001`
- **Khách Gold (Play-Now-Pay-Later):** `0901000003`
- **Khách Platinum:** `0901000004`
- **Lễ tân HN Bách Khoa:** `staff_hn1`
- **Quản lý HN Bách Khoa:** `manager_hn1`
- **System Admin (Bị `DENY` PII khách):** `admin`

## Bộ tài liệu Spec (`specs/`)
- `specs/00-constitution.md` — Nguyên tắc dự án & ánh xạ 100% giáo trình DB
- `specs/01-domain-requirements.md` — Nghiệp vụ & 18 Business Rules
- `specs/02-database-spec.md` — 6 Schemas, 27 bảng, ERD, 3NF, SP, Trigger, Indexed View, Temporal Table, Security
- `specs/03-ui-ux-spec.md` — Giao diện test-ready & DB Lab Demo
- `specs/04-api-architecture.md` — Kiến trúc FastAPI Hybrid & REST Contracts
- `specs/05-team-and-git-plan.md` — Phân công 3 thành viên & Git Workflow
- `specs/06-test-harness.md` — 4 Hard Gates (`G1`–`G4`), Test Matrix & Circuit Breaker
