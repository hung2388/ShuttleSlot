# Playbook Thành viên B — Dữ liệu mẫu, Kiểm thử thủ công & Tài liệu

> **Nguyên tắc vàng:** Bạn CHỈ sửa đúng 3 file được giao dưới đây, tuyệt đối không sửa file trong `backend/`, `db/00`–`08a`, hay 7 trang HTML lõi.

## Nhiệm vụ 1: Bổ sung dữ liệu mẫu (`db/08b_extra_sample_data.sql`)
1. Mở file `db/08b_extra_sample_data.sql`.
2. Copy mẫu `IF NOT EXISTS (...) INSERT INTO pos.Products ...` để thêm 5–8 sản phẩm nước/cầu/phụ kiện cho các chi nhánh (`BranchID` = 1, 2, 3) và 2 mã Voucher mới.
3. Mở SSMS, chạy thử `08b_extra_sample_data.sql` trên `ShuttleSlotDB` thấy báo `Commands completed successfully` là đạt!
4. Tạo nhánh `feat/b-extra-seed-data`, commit và mở Pull Request lên GitHub.

## Nhiệm vụ 2: Kiểm thử thủ công & Chụp ảnh (`docs/test-cases.md`)
1. Chạy app: `.\.venv\Scripts\uvicorn.exe backend.app.main:app --reload` và mở `http://127.0.0.1:8000`.
2. Thực hiện lần lượt 12 kịch bản trong `docs/test-cases.md`, ghi `PASS`/`FAIL` và chụp ảnh màn hình lưu vào `docs/screenshots/`.
3. Tạo nhánh `feat/b-manual-qa-docs`, commit và mở Pull Request.

## Câu trả lời chuẩn khi bảo vệ vấn đáp
- *"Em phụ trách chuẩn bị dữ liệu mẫu mở rộng trong `db/08b_extra_sample_data.sql` đảm bảo đúng khóa ngoại `BranchID`, không trùng `SKU` trong cùng chi nhánh, giá & tồn kho >= 0, và thực hiện bộ test case kiểm thử end-to-end trong `docs/test-cases.md`."*
