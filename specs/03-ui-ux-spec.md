# ShuttleSlot — Spec 03: Functional Test-Ready UI/UX Specification

> **Version:** 1.0.0  
> **Mode:** Functional Test-Ready UI (ưu tiên sạch sẽ, dễ thao tác test & trình chiếu bảo vệ môn Database trước Chủ nhật; thiết kế tách rõ CSS tokens để dễ nâng cấp thẩm mỹ sau).  
> **Depends on:** `specs/01-domain-requirements.md`, `specs/02-database-spec.md`

---

## 1. Triết lý & Stack Frontend

- **Stack:** HTML5 + CSS3 + Vanilla JavaScript (ES Modules / clean helper files) + **Bootstrap 5.3 (CDN)** + **Bootstrap Icons** + **Leaflet.js (OpenStreetMap)** + **Chart.js**.
- **Giao diện sạch, rõ dữ liệu (Light Mode mặc định):** Dễ nhìn trên máy chiếu phòng học, tập trung vào **bảng biểu, lưới khung giờ, trạng thái màu ngữ nghĩa và thao tác test nhanh**.
- **Design Tokens cơ bản (`frontend/assets/css/app.css`):**
  - Primary Accent: `#059669` (Emerald — xanh thảm sân cầu lông)
  - Secondary Dark: `#0F172A` (Slate Navy)
  - Surface / Background: `#F8FAFC` / `#FFFFFF`
  - Font: `Be Vietnam Pro` (Google Fonts, hỗ trợ dấu tiếng Việt sắc nét) + `JetBrains Mono` cho giờ (`17:30`), giá (`120.000đ`), mã đơn (`SS-20261219-0001`).
- **Quy tắc chống lỗi UX (UX v2 Standard):**
  - Không dùng `alert()` / `prompt()` / `confirm()` mặc định.
  - **Hệ thống báo lỗi kép (Inline + Center Error Panel):** Lỗi nhập thiếu form báo đỏ ngay dưới ô input (`is-invalid`); mọi lỗi nghiệp vụ/API (`400`, `403`, `409`, `422` Pydantic array, `500`) hiển thị **Center Error Panel Modal** nổi bật ở chính giữa màn hình kèm danh sách trường lỗi rõ ràng, mã lỗi kỹ thuật thu gọn và nút Đóng / Tải lại lưới.
  - **Modal xác nhận hủy đơn riêng** trên `my-bookings.html`: Hiển thị chi tiết đơn, số giờ còn lại, mốc chính sách hoàn tiền (`>=24h: 100%`, `6-24h: 50%`, `<6h: 0%`), số tiền dự kiến được hoàn, kênh hoàn tiền và ô lý do hủy.
  - **Checkout 3 bước rõ ràng** trên `booking.html`: (1) Nhập SĐT + Họ tên + checkbox *"Dùng thông tin tài khoản sẵn có"* khi đã đăng nhập → (2) Xác nhận Sân/Ngày/Giờ + nhập & bấm **Áp dụng Voucher live** (`POST /api/bookings/quote`) hiển thị Tổng gốc − Giảm hạng − Giảm Voucher = Còn phải thanh toán → (3) VietQR 15:00 / Hoàn tất Ví & PayLater.
  - **Staff POS (`staff.html`) chuẩn thực tế:** Tạo đơn vãng lai chọn bằng **Tên sân + Ngày (mặc định hôm nay) + Lưới slot mini** (tuyệt đối không bắt nhập `CourtID`/`SlotID`); sắp xếp Panel chi tiết đúng thứ tự (1. Header & Check-in → 2. POS Nước/Cầu → 3. Thuê vợt/giày → 4. **Cuối cùng:** Tổng kết + Chọn PT thanh toán + Chốt hóa đơn + **In hóa đơn chuẩn Bill nhiệt POS K80 80mm**).
  - **Quản trị phân quyền & Bảng giá:** `admin.html` có đầy đủ form Tạo/Đổi Role/Đổi chi nhánh/Khóa-Mở tài khoản `StaffUsers`; `manager.html` có Tab **Nhân sự chi nhánh** (tạo & khóa/mở `Staff` chi nhánh mình) và bảng **Sửa giá trực tiếp** (`PUT /api/manager/pricing`) ngay phía trên phần truy vấn Temporal `AS OF`.
  - **DB Lab Demo (`admin.html`):** Nâng cấp Concurrency Test cho phép chọn **N = 2..50 bots** cùng tranh 1 slot, hiển thị **`@@SPID` thật của SQL Server** và mốc thời gian mili-giây của từng kết nối.

---

## 2. Sơ đồ trang (Sitemap) & Quyền sở hữu file

| File HTML | Vai trò truy cập | Chủ sở hữu | Chức năng chính |
|---|---|---|---|
| `index.html` | Public (Guest/Customer) | **Lead** | Bản đồ Leaflet 3 chi nhánh (2 HN + 1 HCM) kèm điểm sao & địa chỉ + Nút chọn chi nhánh nhảy thẳng sang Đặt sân + Tra cứu đơn nhanh bằng SĐT |
| `booking.html` | Public (Guest/Customer) | **Lead** | **Lưới Đặt Sân Ma trận (Court × 30-min Slots)** + đặt 1 lần / chuyển sang tab Đặt định kỳ (Recurring) + Checkout Drawer (Voucher, Ví, VietQR mô phỏng, Pay-Now-Pay-Later cho Gold/Platinum) |
| `my-bookings.html` | Public (SĐT) & Customer | **Lead** | Tra cứu đơn bằng **SĐT** (Guest) hoặc tự động load theo tài khoản (Customer); xem Vé/Hóa đơn, Hủy sân (xem trước % hoàn tiền), Đổi lịch (Reschedule), chấp nhận Đổi sân khi bảo trì, Viết đánh giá (`Completed`) |
| `login.html` | Public | **Lead** | Đăng nhập / Đăng ký Customer + Đăng nhập Staff/Manager/Admin + **Khối "Đăng nhập nhanh tài khoản Demo"** (1 click đổi giữa Customer Bronze/Gold, Staff HN-HBT, Manager, System Admin lúc bảo vệ!) |
| `staff.html` | Staff / Manager | **Lead** | **Staff Live Court Board & POS**: Xem sân đang chơi/sắp đến trong ngày của chi nhánh, Tạo đơn vãng lai (Tiền mặt), Check-in, Thêm nước/ống cầu/thuê vợt, Đánh dấu trả vợt/hư hỏng, Nạp ví tại quầy, Chốt & In hóa đơn (`@media print`) |
| `manager.html` | Manager | **Lead** | **Manager Analytics & Operations**: 4 KPI + Biểu đồ Chart.js (Doanh thu từ Indexed View, Cơ cấu Tiền sân vs POS, Bảng Window Function `ROW_NUMBER`/`RANK`/`DENSE_RANK`, Mean/Median/Mode/`VAR`/`STDEV`), Quản lý Sân, Tạo lịch Bảo trì + Gửi đề xuất đổi sân, Quản lý Bảng giá động (+ xem lịch sử Temporal `AS OF`), Kho POS, Voucher |
| `admin.html` | System Admin | **Lead** | Quản lý Chi nhánh (`org.Branches`), Quản lý tài khoản Staff/Manager, Cấu hình `SystemSettings` & `Holidays`, Xem `audit.AuditLogs` (phi-PII) + **Tab "DB Lab Demo"** cho buổi bảo vệ! |
| `pricing.html` | Public | **Thành viên C** | Hiển thị ma trận Bảng giá theo chi nhánh & khung giờ (gọi `GET /api/branches/{id}/pricing`) + Nội quy sân |
| `profile.html` | Customer | **Thành viên C** | Xem thông tin cá nhân, Hạng thành viên (thanh tiến độ lên hạng), Số dư ví + Lịch sử `WalletTransactions`, Nút Nạp tiền mô phỏng, Đổi SĐT/Mật khẩu |
| `about.html` | Public | **Thành viên C** | Giới thiệu hệ thống chuỗi sân ShuttleSlot & danh sách đánh giá khách hàng (`GET /api/reviews`) |

> **Kiến trúc tách module song song:** 7 trang lõi (`index`, `booking`, `my-bookings`, `login`, `staff`, `manager`, `admin`) và 3 trang thông tin/hồ sơ (`pricing`, `profile`, `about`) được tách file độc lập hoàn toàn để nhóm phát triển song song không phát sinh xung đột merge.

---

## 3. Đặc tả chi tiết 4 Màn hình trọng tâm

### 3.1 Bản đồ chọn chi nhánh (`index.html`)
- Bản đồ **Leaflet.js** (cao ~420px) hiển thị 3 marker tại Hà Nội (2) và TP.HCM (1) kèm nút lọc nhanh thành phố (`Tất cả` / `Hà Nội` / `TP.HCM`).
- Click marker hoặc thẻ chi nhánh bên cạnh hiện popup: Tên chi nhánh, Địa chỉ, Giờ mở cửa hôm nay, Điểm đánh giá trung bình (`vw_BranchRatings`), Số sân hoạt động + nút **"Xem lịch & Đặt sân"**.
- Bên dưới có ô **"Tra cứu đơn nhanh bằng Số điện thoại"** cho Guest kiểm tra hoặc hủy đơn mà không cần đăng nhập.

### 3.2 Lưới Đặt Sân 30 phút (`booking.html`)
- **Thanh điều khiển trên cùng:** Chọn Chi nhánh | Chọn Ngày (`PlayDate`, tối đa 30 ngày tới) | Lọc Loại sân (`All` / `Standard` / `VIP` / `Competition`) | Nút chuyển chế độ **`Đặt theo ngày`** vs **`Đặt cố định định kỳ (Recurring -5%)`**.
- **Lưới Ma trận Thời gian (Court × TimeSlot):**
  - Hàng = Sân đang hoạt động của chi nhánh (cột tên sân dính cố định bên trái `position: sticky`).
  - Cột = Các slot 30 phút nằm trong `BranchOperatingHours` của ngày đã chọn.
  - **Quy ước màu ô (Semantic Grid Colors):**
    - `Trống (Thường)`: Nền trắng, viền xám nhạt, hiện giá gọn (vd `45k`).
    - `Trống (Giờ vàng Peak)`: Nền vàng nhạt (`#FEF9C3`), có ký hiệu `★`.
    - `Đang chọn`: Nền xanh Emerald (`#059669`), chữ trắng.
    - `Đã đặt (Booked)`: Nền xám đậm (`#CBD5E1`), khóa bấm.
    - `Đang giữ chỗ (Held)`: Nền cam nhạt (`#FDE68A`), khóa bấm.
    - `Bảo trì (Maintenance)`: Sọc chéo xám + icon cờ lê, khóa bấm.
    - `Quá giờ (Quá khứ)`: Mờ (`opacity: 0.4`), khóa bấm.
  - Khách click chọn nhiều ô tùy ý trên 1 hoặc nhiều sân trong cùng ngày → Thanh **Sticky Bottom Bar** hiện số slot, danh sách sân/giờ, tổng tiền sân tạm tính + nút **"Tiếp tục thanh toán"**.
- **Checkout Modal / Offcanvas:**
  - Nếu chưa đăng nhập: Hiện ô nhập **Số điện thoại (bắt buộc)** + **Họ tên (tùy chọn)** + lưu ý "Đăng nhập để tích điểm, dùng Ví & Play-Now-Pay-Later".
  - Ô nhập **Mã Voucher** + nút Áp dụng (hiển thị chi tiết: Tiền sân - Giảm thành viên - Giảm định kỳ - Giảm Voucher = **Tổng thanh toán**).
  - Chọn phương thức: `Chuyển khoản VietQR (Mô phỏng)` | `Ví nội bộ` (chỉ hiện khi đã đăng nhập, kèm số dư hiện tại) | `Play-Now-Pay-Later` (chỉ bật khi tài khoản là **Gold/Platinum** và còn hạn mức).
  - Sau khi bấm đặt online VietQR: hiện đồng hồ đếm ngược 15:00 (`HoldExpiresAt`) + mã QR mô phỏng + nút **"Xác nhận đã chuyển khoản (Demo)"** → gọi `usp_ConfirmBookingPayment` → hiện Vé điện tử có `BookingCode`.

### 3.3 Màn hình Nhân viên Quầy (`staff.html`)
- Bố cục 2 cột:
  - **Trái (7/12):** Danh sách/Bảng các đơn hôm nay của chi nhánh + ô tìm nhanh theo **SĐT** hoặc **`BookingCode`** + nút **"+ Tạo đơn vãng lai (Tiền mặt)"**.
  - **Phải (5/12):** Panel thao tác đơn đang chọn:
    - Trạng thái hiện tại + Nút **`Check-in`** (khi `Confirmed`).
    - Khối **POS Bán hàng**: chọn nước/ống cầu (hiện sẵn tồn kho `StockQuantity`) + số lượng → Thêm vào hóa đơn (Trigger tự trừ kho & cập nhật tổng tiền ngay lập tức!).
    - Khối **Thuê dụng cụ**: thêm vợt/giày thuê → nút **`Trả nguyên vẹn`** hoặc **`Báo hỏng (+ phí đền bù)`**.
    - Nút **`Chốt hóa đơn & Hoàn tất`** (thu phần còn thiếu bằng Tiền mặt / Chuyển khoản / Ví) + nút **`In hóa đơn`**.

### 3.4 Màn hình Chủ sân (`manager.html`) & Tab "DB Lab Demo" (`admin.html`)
- **Manager (`manager.html`)** gồm 5 Tab rõ ràng:
  1. `Analytics & Thống kê`: Bộ lọc chi nhánh & khoảng ngày → hiển thị 4 KPI + Biểu đồ doanh thu ngày (Chart.js đọc từ **Indexed View `WITH (NOEXPAND)`**) + Khối **Thống kê toán học SQL Server** (`AVG`, **Median `PERCENTILE_CONT(0.5)`**, **Mode khung giờ đông nhất**, **`VAR`**, **`STDEV`**) + Bảng **Xếp hạng Sân** (`ROW_NUMBER`, `RANK`, `DENSE_RANK`).
  2. `Sân & Bảo trì`: CRUD sân (Soft Delete) + Form tạo bảo trì. Nếu có xung đột đơn khách, hiển thị ngay danh sách đơn bị ảnh hưởng + dropdown chọn sân thay thế trống để bấm **"Chuyển sân miễn phí"** hoặc **"Hủy & Hoàn 100%"**!
  3. `Bảng giá động & Lịch sử Temporal`: Chỉnh giá theo chi nhánh/loại sân/loại ngày/khung giờ + ô chọn thời điểm quá khứ (`AS OF`) để truy vấn trực tiếp bảng **Temporal `org.PricingRulesHistory`**!
  4. `Kho POS & Voucher`: Quản lý tồn kho sản phẩm (highlight cảnh báo sắp hết hàng) & tạo mã Voucher.
- **System Admin (`admin.html`)** gồm 4 Tab:
  1. `Chi nhánh & Nhân sự`: Quản lý `org.Branches`, `org.StaffUsers`, `org.SystemSettings`, `org.Holidays`. (Tuyệt đối không có tab xem thông tin khách hàng!).
  2. `Audit Logs`: Xem bảng `audit.AuditLogs` (lọc theo bảng/hành động).
  3. **`DB Lab Demo` (Tab ăn điểm tuyệt đối khi bảo vệ!):**
     - **Demo 1 — Concurrency Race Condition Test:** Chọn 1 sân + ngày + slot trống → bấm **"Bắn 2 request đặt trùng cùng lúc"** (`Promise.all`) → hiển thị kết quả song song 2 thẻ: Request #1 `201 Created` (Thành công), Request #2 `409 Conflict — SLOT_ALREADY_BOOKED` (Bị chặn bởi SQL Server Lock & Filtered Unique Index!) kèm thời gian phản hồi ms.
     - **Demo 2 — SQL Injection Sandbox:** Ô nhập tên sân tìm kiếm (có sẵn nút điền mẫu `' OR 1=1 --`) → gọi `GET /api/demo/sqli-compare` hiển thị 2 bảng cạnh nhau: Bên trái **Vulnerable String Concat** (bị lộ toàn bộ sân kể cả sân Inactive/Deleted!), Bên phải **Safe Parameterized Query** (trả 0 kết quả, an toàn tuyệt đối!) + hiển thị nguyên văn câu lệnh SQL 2 bên để giảng viên xem.
     - **Demo 3 — SQL Server Role Privacy Proof:** Nút **"Kiểm chứng `role_sys_admin` bị chặn PII"** → chạy `EXECUTE AS USER = 'user_sys_admin_demo'` thử `SELECT` trên `org.Branches` (Thành công ✅) vs `customer.Customers` (Bị từ chối ❌ `SELECT permission was denied`) và trả nguyên thông báo lỗi từ SQL Server Engine ra màn hình!
