# ShuttleSlot — Spec 01: Domain Requirements & Business Rules

> **Version:** 1.0.0  
> **Depends on:** `specs/00-constitution.md`

---

## 1. Tổng quan bài toán & Quy mô mô phỏng

**ShuttleSlot** là hệ thống quản lý & đặt sân cầu lông cho một chuỗi **3 chi nhánh** tại Việt Nam (2 chi nhánh Hà Nội, 1 chi nhánh TP.HCM), tổng cộng **20 sân cầu lông** mẫu trong bộ dữ liệu lõi:

| BranchCode | Tên chi nhánh | Thành phố | Tọa độ (Leaflet Map) | Số sân mẫu | Giờ mở cửa (T2–T6) | Giờ mở cửa (T7–CN) |
|---|---|---|---|---|---|---|
| `HN-HBT` | ShuttleSlot Bách Khoa (Hai Bà Trưng) | Hà Nội | `21.0055, 105.8431` | 8 sân (5 Standard, 2 VIP, 1 Competition) | 06:00 – 22:00 | 05:00 – 23:00 |
| `HN-CG` | ShuttleSlot Cầu Giấy | Hà Nội | `21.0362, 105.7906` | 6 sân (4 Standard, 2 VIP) | 06:00 – 22:00 | 05:00 – 23:00 |
| `HCM-Q7` | ShuttleSlot Phú Mỹ Hưng (Quận 7) | TP.HCM | `10.7295, 106.7218` | 6 sân (3 Standard, 2 VIP, 1 Competition) | 06:00 – 22:00 | 05:00 – 23:00 |

- Khách hàng chọn chi nhánh trực quan trên **bản đồ tương tác (Leaflet.js + OpenStreetMap)** hoặc danh sách chi nhánh trước khi xem lưới sân trống.
- Mỗi chi nhánh có **Giờ hoạt động riêng** (T2–T6 vs T7–CN), **Bảng giá riêng** và **Kho sản phẩm POS riêng**.

---

## 2. Phân vai người dùng (Actors & Permissions Matrix)

Hệ thống gồm **4 vai trò thực tế** (Guest và Customer được gộp theo nguyên tắc không ép đăng nhập):

| Vai trò | Định nghĩa | Quyền hạn chính | Giới hạn bắt buộc |
|---|---|---|---|
| **Guest / Customer** | Khách vãng lai không đăng nhập **hoặc** Khách có tài khoản | **Không đăng nhập (Guest):** Xem bản đồ/sân/giá, đặt sân online (nhập SĐT + thanh toán 100% chuyển khoản mô phỏng), tra cứu & hủy đơn bằng **SĐT**.<br>**Có tài khoản (Customer):** Tất cả quyền Guest + Lưu lịch sử, Ví nội bộ (nạp/trả/nhận hoàn), Tích điểm & 4 hạng thành viên, Quyền **Play-Now-Pay-Later** (Gold/Platinum), Đặt lịch định kỳ, Đổi lịch, Đánh giá sân (`Completed`), Nhận thông báo in-app. | Guest không được dùng Ví, không tích điểm, không Play-Now-Pay-Later, không đánh giá sân. |
| **Staff (Lễ tân)** | Nhân viên trực tại **1 chi nhánh cố định** (`BranchID`) | Tạo đơn vãng lai (thu tiền mặt trước khi chơi), Check-in khách đến, Thêm nước/ống cầu/thuê vợt vào hóa đơn (POS), Đánh dấu trả vợt/phí hư hỏng, Chốt & in hóa đơn, Nạp tiền vào Ví cho khách tại quầy, Hỗ trợ chuyển sân cho khách khi bảo trì. | Chỉ thao tác trên dữ liệu thuộc `BranchID` của mình; không sửa bảng giá hay cấu hình hệ thống. |
| **Manager (Chủ sân / Quản lý chi nhánh)** | Quản lý vận hành tại **1 chi nhánh** (hoặc toàn chuỗi nếu `BranchID IS NULL`) | Quản lý Sân, tạo lịch Bảo trì + gửi đề xuất đổi sân/hoàn tiền cho khách, Quản lý Bảng giá động (có lịch sử Temporal), Quản lý Kho POS & Voucher, Xem Dashboard Phân tích & Thống kê (Window Functions, Median, Mode, Var, Stdev). | Không được tạo tài khoản Admin hoặc xóa cứng lịch sử tài chính. |
| **System Admin** | Quản trị kỹ thuật & hạ tầng | Quản lý Chi nhánh (`org.Branches`), Quản lý tài khoản Staff/Manager & Role, Cấu hình tham số hệ thống (`SystemSettings`, `Holidays`), Xem `audit.AuditLogs` (đã tách PII), Chạy công cụ **DB Lab Demo** (Concurrency / SQLi Sandbox / Statistics). | **CẤM TUYỆT ĐỐI xem PII khách hàng** (bị `DENY` trực tiếp tại SQL Server trên toàn bộ schema `customer` và cột `GuestName`, `GuestPhone` của `booking.Bookings`). |

---

## 3. Quy tắc nghiệp vụ cốt lõi (Business Rules — BR)

### 3.1 Cơ sở vật chất, Khung giờ & Bảng giá động
- **BR-01 (Phân loại sân):** Mỗi sân có Hạng (`Standard`, `VIP`, `Competition`), Mặt sân (`PVC`, `Wood`, `Cement`), Khu vực (`Zone`), Trong nhà (`IsIndoor`), Điều hòa (`HasAC`), Trạng thái (`Active`, `Maintenance`, `Inactive`).
- **BR-02 (Khung giờ 30 phút & Không xuyên nửa đêm):**
  - Toàn hệ thống chuẩn hóa 36 khung giờ (`org.TimeSlots`) bước nhảy **30 phút** từ `05:00` đến `23:00`.
  - **Không giới hạn thời lượng tối thiểu/tối đa cố định:** khách đặt tối thiểu 1 slot (30p), tối đa từ giờ bắt đầu đến hết giờ đóng cửa của chi nhánh trong **cùng 1 ngày** (`PlayDate`). **Không cho phép** đặt vắt từ hôm nay sang ngày mai trong cùng 1 khoảng liên tục.
  - Chỉ cho phép đặt các slot nằm trong khung giờ hoạt động (`org.BranchOperatingHours`) ứng với thứ của `PlayDate` (T2–T6 `Weekday` vs T7–CN `Weekend`).
- **BR-03 (Bảng giá động & Tính vắt khung giờ):**
  - Giá mỗi slot 30 phút phụ thuộc 4 chiều: `BranchID` × `CourtType` × `DayCategory` (`Holiday` ưu tiên cao nhất → `Weekend` → `Weekday`) × `TimeBand` (`OffPeak`, `Normal`, `Peak`, `LateNight`).
  - Quy ước `TimeBand` chuẩn trên `org.TimeSlots`:
    - `OffPeak`: `05:00–09:00` và `12:00–16:00`
    - `Normal`: `09:00–12:00` và `16:00–17:00`
    - `Peak` (Giờ vàng): `17:00–21:00`
    - `LateNight`: `21:00–23:00`
  - Đặt vắt qua nhiều khung giá (vd `16:30–18:30`) sẽ tính chính xác giá từng slot 30 phút bằng SQL Function rồi cộng dồn.
  - Giảm giá thành viên (`MembershipTiers.DiscountPercent`) áp dụng lên phần tiền sân (`CourtSubtotal`) ở bảng hóa đơn `booking.Invoices`.
- **BR-04 (Price Snapshot + Temporal History):**
  - Mỗi dòng trong `booking.BookingSlots` lưu cứng `UnitPrice` tại thời điểm tạo đơn → đơn cũ không bao giờ thay đổi giá khi bảng giá mới được cập nhật.
  - Bảng `org.PricingRules` bật `SYSTEM_VERSIONING = ON` (SQL Server Temporal Table) để tự động lưu lịch sử giá vào `org.PricingRulesHistory`.

### 3.2 Đặt sân, Thanh toán, Hủy & Đổi lịch
- **BR-05 (1 Booking → N Slots / Nhiều sân):** Một đơn đặt có thể chọn nhiều slot trên 1 sân hoặc nhiều sân trong cùng 1 chi nhánh trong cùng 1 giao dịch nguyên tử (Atomic Transaction).
- **BR-06 (Chống đặt trùng tuyệt đối):** Một cặp `(CourtID, PlayDate, SlotID)` chỉ được phép tồn tại **tối đa 1 dòng** ở trạng thái `'Held'` hoặc `'Booked'` trong `booking.BookingSlots` (cưỡng chế bởi Filtered Unique Index + `UPDLOCK, HOLDLOCK` trong SP).
- **BR-07 (Trạng thái Booking & Thanh toán 100% — Không dùng cọc, Không dùng No-Show):**
  - Bộ trạng thái duy nhất gồm 6 trạng thái:
    1. `PendingPayment`: Đơn online đang giữ chỗ tạm trong **15 phút** (`HoldExpiresAt = CreatedAt + 15m`), chờ thanh toán 100%.
    2. `Confirmed`: Đã thanh toán đủ 100% tiền sân (online qua Chuyển khoản/Ví, hoặc offline tại quầy trả tiền mặt trước khi chơi), **hoặc** là đơn `PayLater` của hội viên Gold/Platinum.
    3. `CheckedIn`: Khách đã tới quầy nhận sân và đang chơi (có thể phát sinh thêm POS/Thuê vợt).
    4. `Completed`: Đã kết thúc buổi chơi và thanh toán đủ 100% toàn bộ hóa đơn (tiền sân + POS + thuê vợt).
    5. `Cancelled`: Đã hủy (slot chuyển về `'Released'` để người khác đặt lại ngay).
    6. `Expired`: Quá 15 phút giữ chỗ `PendingPayment` chưa thanh toán (slot tự động chuyển về `'Released'`).
  - **Phương thức thanh toán theo đối tượng:**
    - `Cash` (Tiền mặt): **Chỉ áp dụng cho đơn Walk-In / thanh toán tại quầy** có nhân viên Staff xác nhận (trả trước khi vào sân). Khách tự đặt online KHÔNG được chọn tiền mặt.
    - `BankTransfer` (VietQR mô phỏng): Áp dụng cho cả Guest lẫn Customer online/tại quầy.
    - `Wallet` (Ví nội bộ): Chỉ áp dụng cho Customer đã đăng nhập và đủ số dư (`WalletBalance >= Amount`).
- **BR-08 (Tra cứu đơn Guest bằng Số điện thoại):**
  - Khách không đăng nhập chỉ cần nhập **Số điện thoại** (tùy chọn nhập tên) khi đặt online; hệ thống vẫn cấp `BookingCode` (vd `SS-20261219-0001`) trên vé.
  - Khách không đăng nhập tra cứu danh sách đơn sắp tới / lịch sử / hủy đơn chỉ bằng **Số điện thoại** (không bắt buộc nhớ `BookingCode`).
- **BR-09 (Chính sách Hủy & Hoàn tiền):**
  - Tính theo khoảng cách từ thời điểm hủy đến `Min(StartTime)` sớm nhất của đơn:
    - Hủy trước **≥ 24 giờ**: hoàn **100%** số tiền đã thanh toán.
    - Hủy trước từ **6 giờ đến < 24 giờ**: hoàn **50%** số tiền đã thanh toán.
    - Hủy trước **< 6 giờ**: hoàn **0%** (không hoàn tiền).
  - **Ngoại lệ bảo trì từ phía chủ sân:** Luôn hoàn **100%** bất kể sát giờ.
  - **Kênh hoàn tiền:** Nếu là Customer có tài khoản → tự động cộng thẳng vào `WalletBalance` + ghi `WalletTransactions` (`Refund`) + `Payments` (`Refund`, `Completed`). Nếu là Guest → ghi `Payments` (`Refund`, `PendingBankTransfer`) để lễ tân chuyển khoản trả lại.
- **BR-10 (Đổi lịch / Đổi sân — Reschedule):**
  - Áp dụng cho đơn `Confirmed` còn cách giờ chơi ≥ 6 giờ (hoặc Staff hỗ trợ).
  - Thực hiện trong **1 Transaction duy nhất**: nhả slot cũ (`Released`) + kiểm tra & khóa slot mới (`Booked`) + tính lại `CourtSubtotal`. Nếu giá mới cao hơn → thu thêm phần chênh lệch (từ Ví/Chuyển khoản/Tiền mặt); nếu giá mới thấp hơn → hoàn phần chênh vào Ví (Customer) hoặc ghi nhận hoàn (Guest).

### 3.3 Bảo trì sân & Đổi sân cho khách bị ảnh hưởng
- **BR-11 (Luồng bảo trì an toàn):**
  1. Manager yêu cầu bảo trì `CourtID` vào ngày `MaintenanceDate`, từ `StartSlotID` đến `EndSlotID`.
  2. SP kiểm tra xem có slot `'Held'`/`'Booked'` nào của khách đang nằm trong khoảng đó không.
  3. **Nếu KHÔNG có đơn trùng:** Lịch bảo trì lập tức chuyển `Status = 'Active'` và khóa các slot đó trên lưới đặt sân.
  4. **Nếu CÓ đơn trùng:** Lịch bảo trì tạo ở trạng thái `'PendingConflict'`, đánh dấu `NeedsReassignment = 1` trên các booking bị ảnh hưởng, trả về danh sách đơn trùng + danh sách **các sân trống thay thế cùng khung giờ** tại chi nhánh đó, và tự động tạo `Notification` thông báo cho khách (nếu khách có tài khoản).
  5. Với mỗi đơn trùng, khách (hoặc Staff thao tác giúp khách sau khi gọi điện) chọn 1 trong 2 phương án:
     - **Đổi sang sân trống khác (`usp_ReassignCourt`):** Chuyển `CourtID` trên `BookingSlots` trong 1 Transaction, **giữ nguyên `UnitPrice` đã trả (miễn phí nâng hạng nếu đổi lên sân VIP!)**.
     - **Hủy & Hoàn 100% (`usp_CancelBooking` với cờ `IsMaintenanceCancel = 1`):** Hủy đơn và hoàn 100% tiền đã trả.
  6. Ngay khi số đơn trùng còn lại bằng 0, Manager kích hoạt (hoặc SP tự kích hoạt) lịch bảo trì sang `'Active'`.

### 3.4 Đặt lịch cố định định kỳ (Recurring Booking)
- **BR-12 (Recurring với bỏ qua ngày trùng & giảm 5%):**
  - Khách chọn: `BranchID`, `CourtID`, danh sách thứ trong tuần (vd T3, T5, T7), `StartSlotID`..`EndSlotID`, `StartDate`..`EndDate` (tối đa 90 ngày).
  - Bước xem trước (`Preview`): Multi-statement TVF `booking.fn_ExpandRecurringDates` sinh danh sách tất cả ngày thỏa mãn và đối chiếu trạng thái từng ngày (`Available` vs `Conflict`, kèm gợi ý sân thay thế nếu ngày đó trùng).
  - Bước xác nhận (`Create`): SP tạo `booking.RecurringPlans`, sinh các đơn `Confirmed`/`PendingPayment` cho **toàn bộ các ngày hợp lệ và bỏ qua các ngày trùng** (hoặc dùng sân thay thế khách chọn), đồng thời áp dụng **giảm giá định kỳ 5%** (`RecurringDiscount`) trên tiền sân, thanh toán 100% toàn gói (hoặc `PayLater` nếu là Gold/Platinum trong hạn mức).

### 3.5 Hạng thành viên, Tích điểm & Ví nội bộ
- **BR-13 (4 Hạng thành viên & Play-Now-Pay-Later):**

| Hạng (`TierName`) | Tổng chi tiêu tích lũy (`MinTotalSpent`) | Giảm giá tiền sân | Quyền Play-Now-Pay-Later | Số đơn PayLater chưa trả tối đa |
|---|---:|---:|:---:|---:|
| `Bronze` | 0 đ | 0% | Không | 0 |
| `Silver` | 2.000.000 đ | 5% | Không | 0 |
| `Gold` | 5.000.000 đ | 10% | **Có** | 2 đơn |
| `Platinum` | 10.000.000 đ | 15% | **Có** | 5 đơn |

- **BR-14 (Tích điểm & Tự động xét thăng hạng):**
  - Khi hóa đơn được thanh toán (`Payments` loại `Payment`, `Completed`): cộng `TotalSpent += Amount`, cộng `LoyaltyPoints += FLOOR(Amount / 10000)`.
  - Trigger/SP tự động kiểm tra nếu `TotalSpent` vượt ngưỡng hạng cao hơn → cập nhật `TierID` mới và tự động tạo `Notification` chúc mừng lên hạng!
- **BR-15 (Ví nội bộ):**
  - Số dư `WalletBalance` luôn `>= 0` (CHECK constraint).
  - Mọi biến động số dư (Nạp tiền `TopUp`, Thanh toán `BookingPayment`/`PosPayment`, Hoàn tiền `Refund`) đều phải ghi lịch sử vào `customer.WalletTransactions` kèm `BalanceBefore` và `BalanceAfter` trong cùng 1 Transaction.

### 3.6 Dịch vụ quầy POS, Voucher, Reviews & Notifications
- **BR-16 (POS Bán hàng tiêu hao & Cho thuê dụng cụ):**
  - Hàng tiêu hao (`ItemKind = 'Consumable'`: nước, ống cầu): khi thêm vào `pos.InvoiceProductItems`, Trigger tự động kiểm tra tồn kho (chặn và ROLLBACK nếu `StockQuantity < Quantity`), trừ `StockQuantity`, và cộng dồn `Invoices.PosSubtotal`.
  - Dụng cụ cho thuê (`ItemKind = 'Rental'`: vợt, giày): thêm vào `pos.EquipmentRentals` (`RentalStatus = 'Rented'`), trừ số lượng đang có sẵn trong kho; khi khách trả (`Returned` hoặc `Damaged` + nhập `DamageFee`), cộng lại kho (nếu không hỏng mất) và cập nhật `Invoices.RentalSubtotal`.
- **BR-17 (Voucher):**
  - Hỗ trợ giảm `%` (có trần `MaxDiscountAmount`) hoặc giảm tiền cố định (`Fixed`).
  - Kiểm tra điều kiện: đang `IsActive = 1`, thời gian hiện tại nằm trong `[ValidFrom, ValidTo]`, `CourtSubtotal >= MinOrderAmount`, `UsedCount < MaxUsage`, và số lần dùng của `CustomerID`/`GuestPhone` `< UsagePerUser`.
  - Thứ tự tính giảm giá trên tiền sân (không chồng chéo vượt 100%): `RecurringDiscount` (nếu có) + `MemberDiscount` (nếu có tài khoản) + `VoucherDiscount` (nếu nhập mã), làm tròn xuống VND, `FinalAmount` tối thiểu bằng `0`.
- **BR-18 (Reviews & Notifications):**
  - Chỉ Customer đã đăng nhập có Booking ở trạng thái `Completed` mới được viết Review (tối đa **1 Review / 1 Booking**, cưỡng chế bởi `UNIQUE (BookingID)`).
  - Thông báo in-app (`customer.Notifications`) tự động phát sinh khi: Xác nhận đặt sân, Bảo trì ảnh hưởng đơn, Hoàn tiền hủy sân, Lên hạng thành viên.

---

## 4. Các trường hợp biên bắt buộc xử lý (Critical Edge Cases)

1. **Double-Booking Race Condition:** 2 request đặt cùng `CourtID`, `PlayDate`, `SlotID` tại cùng 1 mili-giây → đúng 1 request thành công (`201 Created`), request còn lại nhận lỗi `409 Conflict` (`SLOT_ALREADY_BOOKED`) và giao diện tự reload lưới sân.
2. **Hold Expired đúng lúc bấm thanh toán:** Khách giữ chỗ lúc 10:00 (hết hạn 10:15), đến 10:16 mới bấm xác nhận thanh toán → SP kiểm tra `HoldExpiresAt < SYSDATETIME()`, chuyển đơn sang `Expired`, nhả slot và từ chối thanh toán (`BOOKING_HOLD_EXPIRED`).
3. **Bán quá tồn kho POS đồng thời:** Kho còn 2 chai nước, 2 lễ tân bấm bán mỗi người 2 chai cùng lúc → Trigger/Transaction chặn người thứ 2 bằng lỗi `INSUFFICIENT_STOCK` (`409 Conflict`).
4. **Đặt sân trong quá khứ hoặc ngoài giờ mở cửa:** Chặn ở SP ngay đầu giao dịch (`SLOT_IN_PAST`, `OUTSIDE_OPERATING_HOURS`).
5. **Xóa cứng dữ liệu đang có giao dịch:** Bị chặn bởi `FK NO ACTION` + Trigger `INSTEAD OF` / `AFTER DELETE` (chỉ cho phép Soft Delete `IsDeleted = 1`).
6. **System Admin cố tình gọi API hoặc query DB lấy SĐT khách:** API trả `403 Forbidden`; trực tiếp trong SQL Server, `role_sys_admin` bị engine từ chối bằng `DENY SELECT`.
