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
| TC-13 | Áp voucher `STUDENT10` hợp lệ | Đặt sân đơn `>= 80k`, nhập `STUDENT10` | Giảm 10%, tối đa `30.000`, lưu `booking.VoucherUsages` | `[ ]` |
| TC-14 | Chặn voucher dưới mức tối thiểu / sai mã | Thử `STUDENT10` với đơn `< 80k` hoặc mã không tồn tại | Trả `400 INVALID_VOUCHER`, không tạo usage | `[ ]` |
| TC-15 | Chặn giới hạn lượt dùng voucher | Dùng hết `UsagePerUser` của voucher rồi thử lại | Bị từ chối (`400 INVALID_VOUCHER`) | `[ ]` |
| TC-16 | Hủy đơn sát giờ (`<6h` / `6-24h`) | Hủy booking có `PlayDate`/slot trong `<6h` hoặc `6-24h` | `fn_CalculateRefundRate` trả `0` hoặc `0.5`, trạng thái `Cancelled` | `[ ]` |
| TC-17 | Hoàn tiền Guest vs Customer | Hủy đơn có thanh toán của Guest và của Customer | Guest ghi `PendingBankTransfer`; Customer cộng Ví + `WalletTransactions` | `[ ]` |
| TC-18 | Cô lập POS theo chi nhánh | Gọi `GET /api/staff/products` với `staff_hn1` và `Manager` đổi `branch_id` | Chỉ trả sản phẩm đúng chi nhánh (`IsDeleted=0, IsActive=1`) | `[ ]` |
| TC-19 | Chặn bán vượt tồn kho POS | Thêm `InvoiceProductItems` vượt `StockQuantity` | Trigger/SQL lỗi tồn kho, `raise_from_sql_error` trả `409 INSUFFICIENT_STOCK` | `[ ]` |
| TC-20 | Chặn checkout khi còn đồ thuê | Gọi `POST /api/staff/bookings/{id}/checkout` khi còn `Rented` | Bị chặn `409 UNRETURNED_RENTALS`, không chuyển `Completed` | `[ ]` |
| TC-21 | Idempotency `08b_extra_sample_data.sql` | Chạy lại `08b_extra_sample_data.sql` trên `ShuttleSlotDB` | `Commands completed successfully`, không lỗi trùng | `[ ]` |
| TC-22 | Thiếu / sai JWT token | Gọi `/api/me/profile` hoặc `/api/admin/branches` không có `Bearer` | Trả `401 AUTH_REQUIRED` hoặc `INVALID_TOKEN` | `[ ]` |
| TC-23 | RBAC Staff vs Manager vs Admin | Dùng `staff_hn1` gọi `/api/manager/analytics` và `/api/admin/branches` | Cả hai trả `403 FORBIDDEN` | `[ ]` |
| TC-24 | RBAC Demo Lab cho Manager | Dùng `manager_hn1` gọi `/api/demo/sqli-compare` | Được phép (`200`), không bị `403` như kỳ vọng `Admin-only` | `[ ]` |
| TC-25 | Chặn lệnh nguy hiểm ở SQLi sandbox | Gọi `/api/demo/sqli-compare?keyword=1;DROP%20TABLE%20org.Courts` | Bị chặn `400 SANDBOX_BLOCKED` | `[ ]` |
| TC-26 | Đồng bộ sau F5 & đổi lịch | Tạo booking ở `TC-02`, F5 trên `/my-bookings.html`, test reschedule | Dữ liệu giữ từ DB; đổi lịch `<6h` với non-staff bị `400` | `[ ]` |
