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
| TC-16 | Lọc loại sân trên lưới đặt sân | Mở `/booking.html`, đổi dropdown **Lọc loại sân** lần lượt sang `Standard`, `VIP`, `Competition` | Bảng lưới chỉ hiển thị đúng các sân thuộc loại đã chọn, sau đó chọn lại `Tất cả loại sân` thì hiện đầy đủ | `[ ]` |
| TC-17 | Chọn nhiều slot & cộng tiền tạm tính | Trên `/booking.html`, bấm chọn 2–3 ô trống bất kỳ rồi bấm bỏ chọn 1 ô | Thanh đen dưới đáy hiện đúng số slot (`x slot (x*30 phút)`) và tổng tiền tạm tính cập nhật ngay; bấm `Xóa chọn` thì thanh ẩn đi | `[ ]` |
| TC-18 | Chặn khách thường dùng `Pay-Now-Pay-Later` | Không đăng nhập (hoặc đăng nhập `0901000001`), chọn 1 slot, chọn `Play-Now-Pay-Later`, bấm **Giữ sân & Thanh toán** | Hiện **modal lỗi màu đỏ** báo không đủ điều kiện (`PAY_LATER_NOT_ELIGIBLE`), không tạo đơn | `[ ]` |
| TC-19 | Chặn Guest thanh toán bằng Ví | Không đăng nhập, chọn 1 slot, chọn `Ví nội bộ ShuttleSlot`, bấm **Giữ sân & Thanh toán** | Hiện **modal lỗi màu đỏ** yêu cầu đăng nhập tài khoản để dùng Ví | `[ ]` |
| TC-20 | Staff tạo đơn vãng lai (Walk-in) | Đăng nhập `staff_hn1`, mở `/staff.html`, bấm **+ Đơn vãng lai (Tiền mặt)**, nhập SĐT/sân/ngày/slot trống rồi bấm **Tạo & Thu tiền ngay** | Toast báo tạo đơn thành công kèm mã `SS-...`; bảng bên trái hiện ngay đơn mới trạng thái `Đã xác nhận` / `Đã thanh toán` | `[ ]` |
| TC-21 | Chặn chốt hóa đơn khi chưa trả vợt thuê | Trên `/staff.html`, mở 1 đơn đang chơi, bấm **+ Cho thuê** ở mục Thuê Vợt / Giày, chưa bấm **Đã trả**, bấm thẳng **Chốt hóa đơn & Hoàn tất** | Hiện **modal lỗi màu đỏ** báo chưa trả hết dụng cụ thuê (`UNRETURNED_RENTALS`), đơn không bị đóng | `[ ]` |
| TC-22 | Chặn bán POS vượt tồn kho | Trên `/staff.html`, chọn 1 món ở mục Nước / Ống cầu, nhập số lượng lớn hơn số **Tồn** hiển thị trong dropdown, bấm **+ Thêm** | Hiện **modal lỗi màu đỏ** báo không đủ tồn kho (`INSUFFICIENT_STOCK`), số lượng tồn không bị âm | `[ ]` |
| TC-23 | Đăng ký tài khoản khách mới & đăng nhập | Mở `/login.html`, sang tab **Đăng ký khách**, nhập tên/SĐT mới/mật khẩu `>= 6` ký tự -> bấm **Tạo tài khoản** | Tự chuyển sang `/booking.html`, góc phải navbar hiện `Customer: <Tên vừa đăng ký>` | `[ ]` |
| TC-24 | Đăng nhập sai mật khẩu | Mở `/login.html`, nhập `0901000001` và mật khẩu sai `123456`, bấm **Đăng nhập** | Hiện **modal lỗi màu đỏ** báo sai thông tin đăng nhập, không vào trang trong | `[ ]` |
| TC-25 | Manager bị chuyển trang nếu vào URL Staff/Admin sai quyền | Đăng nhập `0901000001` (Customer), gõ thẳng `/admin.html` hoặc `/manager.html` lên thanh địa chỉ | Hệ thống tự động đá về `/login.html` | `[ ]` |
| TC-26 | Manager tạo bảo trì ngày trống & xem Tab khác trên Admin | Đăng nhập `manager_hn1`, mở `/manager.html`, tab **2. Sân & Bảo trì**, chọn ngày xa chưa có đơn đặt rồi bấm **Kiểm tra & Tạo lịch bảo trì** | Hiện khung xanh báo *"Không có đơn trùng! Lịch bảo trì #... đã kích hoạt (Active)"*; mở lại `/booking.html` đúng ngày/sân đó thấy ô hiện icon `🔧` | `[ ]` |
