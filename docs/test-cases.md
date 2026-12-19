# ShuttleSlot — Manual QA Test Cases (`docs/test-cases.md`)

> **[OWNED BY MEMBER B]** Điền cột Kết quả (`PASS`/`FAIL`) và lưu ảnh chụp màn hình vào `docs/screenshots/`.

| ID | Chức năng kiểm thử | Bước thực hiện ngắn | Kết quả kỳ vọng | Trạng thái |
|---|---|---|---|---|
| TC-01 | Bản đồ 3 chi nhánh | Mở `/index.html`, lọc Hà Nội / TP.HCM, click marker | Hiện đủ 3 cơ sở & điểm đánh giá trung bình | `[ ]` |
| TC-02 | Guest đặt sân không cần đăng nhập | Chọn 2 slot trên `/booking.html`, nhập SĐT, chọn VietQR, bấm Xác nhận Demo | Tạo mã `SS-...`, ô chuyển màu Đã đặt | `[ ]` |
| TC-03 | Guest tra cứu & hủy bằng SĐT | Mở `/my-bookings.html`, nhập SĐT vừa đặt, bấm Hủy đơn | Hoàn 100% (nếu >=24h), ô trên lưới trống lại | `[ ]` |
| TC-04 | Voucher & Ví nội bộ | Đăng nhập `0901000001` (`Password123!`), đặt sân nhập `WELCOME20`, trả bằng Ví | Giảm đúng 20%, trừ số dư Ví | `[ ]` |
| TC-05 | Play-Now-Pay-Later (Gold) | Đăng nhập `0901000003`, chọn `Play-Now-Pay-Later` | Đặt `Confirmed` ngay không cần trả trước | `[ ]` |
| TC-06 | Đặt lịch định kỳ (Recurring) | Tab Đặt định kỳ trên `/booking.html`, bấm Xem trước -> Tạo | Bỏ qua ngày trùng, giảm 5% tiền sân | `[ ]` |
| TC-07 | Staff POS & Thuê vợt | Đăng nhập `staff_hn1`, mở `/staff.html`, Check-in, thêm nước & vợt, trả vợt, Chốt bill | Tồn kho giảm đúng, hóa đơn `Paid` & in được | `[ ]` |
| TC-08 | Manager Analytics & Temporal | Đăng nhập `manager_hn1`, mở `/manager.html` | Hiện biểu đồ Indexed View, Mean/Median/Mode/Var/Stdev, bảng `ROW_NUMBER`/`RANK` & Temporal `AS OF` | `[ ]` |
| TC-09 | Bảo trì & Đổi sân miễn phí | Tab Bảo trì trên `/manager.html`, tạo bảo trì trùng đơn ngày mai | Hiện danh sách đơn trùng + nút Chuyển sân miễn phí | `[ ]` |
| TC-10 | DB Lab Demo: Concurrency | Đăng nhập `admin`, mở `/admin.html`, bấm "Bắn 2 Request đồng thời" | Đúng 1 Thành công / 1 Bị chặn `409` | `[ ]` |
| TC-11 | DB Lab Demo: SQL Injection | Nhập `' OR 1=1 --`, bấm So sánh | Vulnerable lộ toàn bộ sân, Parameterized trả 0 | `[ ]` |
| TC-12 | DB Lab Demo: Role Privacy `DENY` | Bấm "Chạy kiểm chứng phân quyền DB" | `org.Branches` ✅, `customer.Customers` & `GuestPhone` 🚫 Lỗi 229 | `[ ]` |
