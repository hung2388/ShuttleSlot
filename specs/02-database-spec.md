# ShuttleSlot — Spec 02: Deep SQL Server Database Specification

> **Version:** 1.0.0  
> **Target Engine:** Microsoft SQL Server 2022 / 2025 Express (`.\SQLEXPRESS`)  
> **Database Name:** `ShuttleSlotDB`  
> **Depends on:** `specs/00-constitution.md`, `specs/01-domain-requirements.md`

---

## 1. Kiến trúc 6 Schema & Biên giới bảo mật PII

Database `ShuttleSlotDB` được tổ chức thành **6 Schema nghiệp vụ** thay vì dồn hết vào `dbo`, giúp quản trị phân quyền theo mô hình **Schema + Role** cực kỳ sạch sẽ:

| Schema | Vai trò | Số bảng | Quyền của `role_sys_admin` |
|---|---|---:|---|
| `org` | Chi nhánh, Giờ hoạt động, Sân, Tiện ích, Khung giờ, Ngày lễ, Bảng giá (Temporal), Bảo trì, Nhân sự nội bộ, Cấu hình hệ thống | 11 (+1 History) | `GRANT SELECT, INSERT, UPDATE` |
| `customer` | Hạng thành viên, Hồ sơ & PII khách hàng, Ví & Giao dịch ví, Đánh giá, Thông báo | 5 | **`DENY SELECT, INSERT, UPDATE, DELETE` toàn bộ Schema!** |
| `booking` | Voucher, Lịch định kỳ, Đơn đặt sân, Slot khóa chống trùng, Lịch sử dùng Voucher, Hóa đơn, Thanh toán | 7 | Chỉ đọc thống kê phi-PII qua `analytics`; **`DENY SELECT (GuestName, GuestPhone)`** trên `booking.Bookings` |
| `pos` | Sản phẩm quầy (nước, cầu, vợt thuê), Chi tiết bán hàng POS, Theo dõi mượn/trả dụng cụ | 3 | `GRANT SELECT` (xem danh mục) |
| `audit` | Nhật ký thay đổi hệ thống (không lưu SĐT/Email khách) | 1 | `GRANT SELECT` |
| `analytics` | Views báo cáo, Indexed View (`WITH SCHEMABINDING`), Stored Procedures thống kê | 0 (Views/SPs) | `GRANT SELECT, EXECUTE` (các đối tượng phi-PII) |

---

## 2. Sơ đồ Thực thể – Liên kết (ERD — 27 Bảng)

```mermaid
erDiagram
    Branches ||--o{ BranchOperatingHours : "has"
    Branches ||--o{ Courts : "contains"
    Branches ||--o{ PricingRules : "defines"
    Branches ||--o{ StaffUsers : "employs"
    Branches ||--o{ Products : "stocks"
    Branches ||--o{ Bookings : "receives"
    Branches ||--o{ Invoices : "issues"

    Courts ||--o{ CourtAmenities : "has"
    Amenities ||--o{ CourtAmenities : "assigned_to"
    Courts ||--o{ CourtMaintenance : "scheduled"
    Courts ||--o{ BookingSlots : "booked_in"
    Courts ||--o{ Reviews : "reviewed_in"

    TimeSlots ||--o{ BookingSlots : "slot_ref"
    TimeSlots ||--o{ CourtMaintenance : "range_ref"
    TimeSlots ||--o{ RecurringPlans : "range_ref"

    MembershipTiers ||--o{ Customers : "classifies"
    Customers ||--o{ WalletTransactions : "owns"
    Customers ||--o{ Bookings : "places"
    Customers ||--o{ RecurringPlans : "subscribes"
    Customers ||--o{ Reviews : "writes"
    Customers ||--o{ Notifications : "receives"
    Customers ||--o{ VoucherUsages : "redeems"

    RecurringPlans ||--o{ Bookings : "generates"
    Bookings ||--|{ BookingSlots : "locks"
    Bookings ||--|| Invoices : "billed_by"
    Bookings ||--o| VoucherUsages : "applies"
    Bookings ||--o| Reviews : "rated_by"

    Vouchers ||--o{ VoucherUsages : "tracked_in"
    Invoices ||--o{ Payments : "settled_by"
    Invoices ||--o{ InvoiceProductItems : "includes"
    Invoices ||--o{ EquipmentRentals : "rents"

    Products ||--o{ InvoiceProductItems : "sold_in"
    Products ||--o{ EquipmentRentals : "rented_as"
```

---

## 3. Data Dictionary Chi tiết (27 Bảng — SQL Server Types & Constraints)

> **Quy ước chung:**
> - Mọi khóa chính vật lý dùng `INT IDENTITY(1,1)` (trừ `audit.AuditLogs` dùng `BIGINT IDENTITY(1,1)` và `org.SystemSettings` dùng `VARCHAR(50)`).
> - Tiền tệ VND dùng `DECIMAL(12,0)` hoặc `DECIMAL(14,0)` (chính xác tuyệt đối, không sai số dấu phẩy động như `FLOAT`).
> - Chuỗi tiếng Việt dùng `NVARCHAR(...)`; mã code/email/SĐT dùng `VARCHAR(...)`.

### 3.1 Schema `org` (11 bảng + 1 Temporal History)

#### 1. `org.Branches`
| Cột | Kiểu dữ liệu | Ràng buộc / Ghi chú |
|---|---|---|
| `BranchID` | `INT IDENTITY(1,1)` | `PK_Branches` |
| `BranchCode` | `VARCHAR(20)` | `NOT NULL`, `UQ_Branches_Code` (vd: `HN-HBT`, `HN-CG`, `HCM-Q7`) |
| `BranchName` | `NVARCHAR(150)` | `NOT NULL` |
| `City` | `NVARCHAR(50)` | `NOT NULL`, `CK_Branches_City` (`IN (N'Hà Nội', N'TP. Hồ Chí Minh')`) |
| `Address` | `NVARCHAR(255)` | `NOT NULL` |
| `Phone` | `VARCHAR(20)` | `NOT NULL` |
| `Latitude` | `DECIMAL(9,6)` | `NOT NULL`, `CK` (`BETWEEN -90 AND 90`) — hiển thị Leaflet Map |
| `Longitude` | `DECIMAL(9,6)` | `NOT NULL`, `CK` (`BETWEEN -180 AND 180`) — hiển thị Leaflet Map |
| `IsActive` | `BIT` | `NOT NULL DEFAULT 1` |
| `IsDeleted` | `BIT` | `NOT NULL DEFAULT 0` (Soft Delete) |
| `CreatedAt` | `DATETIME2(0)` | `NOT NULL DEFAULT SYSDATETIME()` |
| `DeletedAt` | `DATETIME2(0)` | `NULL` |

#### 2. `org.BranchOperatingHours`
| Cột | Kiểu dữ liệu | Ràng buộc / Ghi chú |
|---|---|---|
| `OperatingHourID` | `INT IDENTITY(1,1)` | `PK` |
| `BranchID` | `INT` | `NOT NULL`, `FK -> org.Branches(BranchID) ON DELETE NO ACTION` |
| `DayType` | `VARCHAR(10)` | `NOT NULL`, `CHECK (DayType IN ('Weekday','Weekend'))` |
| `OpenTime` | `TIME(0)` | `NOT NULL` (vd: `06:00:00` Weekday, `05:00:00` Weekend) |
| `CloseTime` | `TIME(0)` | `NOT NULL`, `CHECK (CloseTime > OpenTime)` (vd: `22:00:00` / `23:00:00`) |
| *(Table Constraint)* | `UQ` | `UNIQUE (BranchID, DayType)` |

#### 3. `org.Courts`
| Cột | Kiểu dữ liệu | Ràng buộc / Ghi chú |
|---|---|---|
| `CourtID` | `INT IDENTITY(1,1)` | `PK` |
| `BranchID` | `INT` | `NOT NULL`, `FK -> org.Branches(BranchID) ON DELETE NO ACTION` |
| `CourtCode` | `VARCHAR(20)` | `NOT NULL` (vd: `S01`, `VIP-01`) |
| `CourtName` | `NVARCHAR(100)` | `NOT NULL` (vd: `Sân 1 - Khu A`) |
| `CourtType` | `VARCHAR(20)` | `NOT NULL`, `CHECK (CourtType IN ('Standard','VIP','Competition'))` |
| `SurfaceType` | `VARCHAR(20)` | `NOT NULL`, `CHECK (SurfaceType IN ('PVC','Wood','Cement'))` |
| `Zone` | `NVARCHAR(50)` | `NOT NULL DEFAULT N'Khu A'` |
| `IsIndoor` | `BIT` | `NOT NULL DEFAULT 1` |
| `HasAC` | `BIT` | `NOT NULL DEFAULT 0` |
| `Status` | `VARCHAR(20)` | `NOT NULL DEFAULT 'Active'`, `CHECK (Status IN ('Active','Maintenance','Inactive'))` |
| `IsDeleted` | `BIT` | `NOT NULL DEFAULT 0` |
| `CreatedAt` | `DATETIME2(0)` | `NOT NULL DEFAULT SYSDATETIME()` |
| `DeletedAt` | `DATETIME2(0)` | `NULL` |
| *(Table Constraint)* | `UQ` | `UNIQUE (BranchID, CourtCode)` |

#### 4. `org.Amenities` & 5. `org.CourtAmenities` *(M:N Decomposition + `ON DELETE CASCADE`)*
- `org.Amenities`: `AmenityID INT IDENTITY(1,1) PK`, `AmenityName NVARCHAR(100) UNIQUE NOT NULL`, `IconName VARCHAR(50) NULL`.
- `org.CourtAmenities`: `CourtID INT FK -> org.Courts(CourtID) ON DELETE CASCADE`, `AmenityID INT FK -> org.Amenities(AmenityID) ON DELETE CASCADE`, `PRIMARY KEY (CourtID, AmenityID)`.

#### 6. `org.TimeSlots` *(36 khung 30 phút cố định + Computed Column `PERSISTED`)*
| Cột | Kiểu dữ liệu | Ràng buộc / Ghi chú |
|---|---|---|
| `SlotID` | `INT IDENTITY(1,1)` | `PK` (1..36 ứng với `05:00-05:30` .. `22:30-23:00`) |
| `StartTime` | `TIME(0)` | `NOT NULL` |
| `EndTime` | `TIME(0)` | `NOT NULL`, `CHECK (EndTime > StartTime)` |
| `SlotDurationMinutes` | `AS DATEDIFF(MINUTE, StartTime, EndTime) PERSISTED` | **Computed Column** (= 30) |
| `TimeBand` | `VARCHAR(20)` | `NOT NULL`, `CHECK (TimeBand IN ('OffPeak','Normal','Peak','LateNight'))` |
| *(Table Constraint)* | `UQ` | `UNIQUE (StartTime, EndTime)` |

#### 7. `org.Holidays`
- `HolidayID INT IDENTITY(1,1) PK`, `HolidayDate DATE UNIQUE NOT NULL`, `HolidayName NVARCHAR(150) NOT NULL`.

#### 8. `org.PricingRules` *(SQL Server Temporal Table `SYSTEM_VERSIONING = ON` → `org.PricingRulesHistory`)*
| Cột | Kiểu dữ liệu | Ràng buộc / Ghi chú |
|---|---|---|
| `PricingRuleID` | `INT IDENTITY(1,1)` | `PK` |
| `BranchID` | `INT` | `NOT NULL`, `FK -> org.Branches(BranchID)` |
| `CourtType` | `VARCHAR(20)` | `NOT NULL`, `CHECK IN ('Standard','VIP','Competition')` |
| `DayCategory` | `VARCHAR(15)` | `NOT NULL`, `CHECK IN ('Weekday','Weekend','Holiday')` |
| `TimeBand` | `VARCHAR(20)` | `NOT NULL`, `CHECK IN ('OffPeak','Normal','Peak','LateNight')` |
| `PricePerSlot` | `DECIMAL(12,0)` | `NOT NULL`, `CHECK (PricePerSlot >= 0)` *(giá cho 1 slot 30 phút)* |
| `IsActive` | `BIT` | `NOT NULL DEFAULT 1` |
| `SysStartTime` | `DATETIME2 GENERATED ALWAYS AS ROW START HIDDEN NOT NULL` | Temporal period start |
| `SysEndTime` | `DATETIME2 GENERATED ALWAYS AS ROW END HIDDEN NOT NULL` | Temporal period end |
| *(Table Constraints)* | `PERIOD` + `UQ` | `PERIOD FOR SYSTEM_TIME (SysStartTime, SysEndTime)`, `UNIQUE (BranchID, CourtType, DayCategory, TimeBand)`, `WITH (SYSTEM_VERSIONING = ON (HISTORY_TABLE = org.PricingRulesHistory))` |

#### 9. `org.CourtMaintenance`
- `MaintenanceID INT IDENTITY(1,1) PK`, `CourtID INT NOT NULL FK -> org.Courts`, `MaintenanceDate DATE NOT NULL`, `StartSlotID INT NOT NULL FK -> org.TimeSlots`, `EndSlotID INT NOT NULL FK -> org.TimeSlots`, `Reason NVARCHAR(255) NOT NULL`, `Status VARCHAR(20) NOT NULL DEFAULT 'PendingConflict' CHECK IN ('PendingConflict','Active','Completed','Cancelled')`, `CreatedByStaffID INT NOT NULL FK -> org.StaffUsers`, `CreatedAt DATETIME2(0) NOT NULL DEFAULT SYSDATETIME()`, `CHECK (EndSlotID >= StartSlotID)`.

#### 10. `org.StaffUsers`
- `StaffID INT IDENTITY(1,1) PK`, `BranchID INT NULL FK -> org.Branches` *(NULL cho Admin toàn hệ thống)*, `Username VARCHAR(50) UNIQUE NOT NULL`, `PasswordHash VARCHAR(255) NOT NULL`, `FullName NVARCHAR(100) NOT NULL`, `Role VARCHAR(20) NOT NULL CHECK IN ('Staff','Manager','Admin')`, `IsActive BIT NOT NULL DEFAULT 1`, `CreatedAt DATETIME2(0) NOT NULL DEFAULT SYSDATETIME()`.

#### 11. `org.SystemSettings`
- `SettingKey VARCHAR(50) PK`, `SettingValue NVARCHAR(200) NOT NULL`, `Description NVARCHAR(255) NULL`, `UpdatedAt DATETIME2(0) NOT NULL DEFAULT SYSDATETIME()`, `UpdatedByStaffID INT NULL FK -> org.StaffUsers`.

---

### 3.2 Schema `customer` (5 bảng — Bị `DENY` toàn bộ với `role_sys_admin`)

#### 12. `customer.MembershipTiers`
- `TierID INT IDENTITY(1,1) PK`, `TierName VARCHAR(20) UNIQUE NOT NULL CHECK IN ('Bronze','Silver','Gold','Platinum')`, `MinTotalSpent DECIMAL(14,0) NOT NULL CHECK (>= 0)`, `DiscountPercent DECIMAL(5,2) NOT NULL CHECK (DiscountPercent BETWEEN 0 AND 100)`, `AllowPayLater BIT NOT NULL DEFAULT 0`, `MaxUnpaidBookings INT NOT NULL DEFAULT 0 CHECK (>= 0)`.

#### 13. `customer.Customers`
- `CustomerID INT IDENTITY(1,1) PK`, `FullName NVARCHAR(100) NOT NULL`, `Phone VARCHAR(15) UNIQUE NOT NULL CHECK (LEN(Phone) >= 9 AND Phone NOT LIKE '%[^0-9+]%')`, `Email VARCHAR(150) UNIQUE NULL`, `PasswordHash VARCHAR(255) NOT NULL`, `TierID INT NOT NULL DEFAULT 1 FK -> customer.MembershipTiers`, `TotalSpent DECIMAL(14,0) NOT NULL DEFAULT 0 CHECK (>= 0)`, `LoyaltyPoints INT NOT NULL DEFAULT 0 CHECK (>= 0)`, `WalletBalance DECIMAL(14,0) NOT NULL DEFAULT 0 CHECK (WalletBalance >= 0)`, `IsActive BIT NOT NULL DEFAULT 1`, `IsDeleted BIT NOT NULL DEFAULT 0`, `CreatedAt DATETIME2(0) NOT NULL DEFAULT SYSDATETIME()`, `DeletedAt DATETIME2(0) NULL`.

#### 14. `customer.WalletTransactions`
- `WalletTxID INT IDENTITY(1,1) PK`, `CustomerID INT NOT NULL FK -> customer.Customers`, `TransactionType VARCHAR(20) NOT NULL CHECK IN ('TopUp','BookingPayment','PosPayment','Refund')`, `Amount DECIMAL(14,0) NOT NULL CHECK (Amount > 0)`, `BalanceBefore DECIMAL(14,0) NOT NULL CHECK (>= 0)`, `BalanceAfter DECIMAL(14,0) NOT NULL CHECK (>= 0)`, `ReferenceCode VARCHAR(30) NULL`, `Note NVARCHAR(255) NULL`, `CreatedByStaffID INT NULL FK -> org.StaffUsers`, `CreatedAt DATETIME2(0) NOT NULL DEFAULT SYSDATETIME()`.

#### 15. `customer.Reviews`
- `ReviewID INT IDENTITY(1,1) PK`, `BookingID INT UNIQUE NOT NULL FK -> booking.Bookings`, `CustomerID INT NOT NULL FK -> customer.Customers`, `BranchID INT NOT NULL FK -> org.Branches`, `CourtID INT NOT NULL FK -> org.Courts`, `Rating TINYINT NOT NULL CHECK (Rating BETWEEN 1 AND 5)`, `Comment NVARCHAR(1000) NULL`, `CreatedAt DATETIME2(0) NOT NULL DEFAULT SYSDATETIME()`.

#### 16. `customer.Notifications` *(Dùng `ON DELETE CASCADE`)*
- `NotificationID INT IDENTITY(1,1) PK`, `CustomerID INT NOT NULL FK -> customer.Customers ON DELETE CASCADE`, `Title NVARCHAR(150) NOT NULL`, `Message NVARCHAR(500) NOT NULL`, `NotificationType VARCHAR(30) NOT NULL CHECK IN ('BookingConfirmed','HoldExpiring','MaintenanceConflict','RefundProcessed','TierUpgraded','General')`, `RelatedBookingID INT NULL`, `IsRead BIT NOT NULL DEFAULT 0`, `CreatedAt DATETIME2(0) NOT NULL DEFAULT SYSDATETIME()`.

---

### 3.3 Schema `booking` (7 bảng)

#### 17. `booking.Vouchers`
- `VoucherID INT IDENTITY(1,1) PK`, `VoucherCode VARCHAR(30) UNIQUE NOT NULL`, `Description NVARCHAR(255) NULL`, `DiscountType VARCHAR(15) NOT NULL CHECK IN ('Percent','Fixed')`, `DiscountValue DECIMAL(12,0) NOT NULL CHECK (DiscountValue > 0)`, `MaxDiscountAmount DECIMAL(12,0) NULL CHECK (MaxDiscountAmount >= 0)`, `MinOrderAmount DECIMAL(12,0) NOT NULL DEFAULT 0 CHECK (>= 0)`, `ValidFrom DATETIME2(0) NOT NULL`, `ValidTo DATETIME2(0) NOT NULL`, `MaxUsage INT NOT NULL CHECK (MaxUsage > 0)`, `UsedCount INT NOT NULL DEFAULT 0 CHECK (UsedCount >= 0)`, `UsagePerUser INT NOT NULL DEFAULT 1 CHECK (UsagePerUser > 0)`, `IsActive BIT NOT NULL DEFAULT 1`, `CHECK (ValidTo > ValidFrom)`, `CHECK (UsedCount <= MaxUsage)`.

#### 18. `booking.RecurringPlans`
- `RecurringPlanID INT IDENTITY(1,1) PK`, `PlanCode VARCHAR(25) UNIQUE NOT NULL`, `BranchID INT NOT NULL FK -> org.Branches`, `CustomerID INT NULL FK -> customer.Customers`, `GuestName NVARCHAR(100) NULL`, `GuestPhone VARCHAR(15) NOT NULL`, `CourtID INT NOT NULL FK -> org.Courts`, `DaysOfWeekCsv VARCHAR(20) NOT NULL` *(vd: `'2,4,6'` theo ISO 1=Mon..7=Sun)*, `StartDate DATE NOT NULL`, `EndDate DATE NOT NULL`, `StartSlotID INT NOT NULL FK -> org.TimeSlots`, `EndSlotID INT NOT NULL FK -> org.TimeSlots`, `DiscountPercent DECIMAL(5,2) NOT NULL DEFAULT 5.00 CHECK (DiscountPercent BETWEEN 0 AND 50)`, `Status VARCHAR(20) NOT NULL DEFAULT 'Active' CHECK IN ('Active','Completed','Cancelled')`, `CreatedAt DATETIME2(0) NOT NULL DEFAULT SYSDATETIME()`, `CHECK (EndDate >= StartDate)`, `CHECK (EndSlotID >= StartSlotID)`.

#### 19. `booking.Bookings`
| Cột | Kiểu dữ liệu | Ràng buộc / Ghi chú |
|---|---|---|
| `BookingID` | `INT IDENTITY(1,1)` | `PK` |
| `BookingCode` | `VARCHAR(25)` | `NOT NULL UNIQUE` (vd: `SS-20261219-0001`) |
| `BranchID` | `INT` | `NOT NULL`, `FK -> org.Branches(BranchID) ON DELETE NO ACTION` |
| `CustomerID` | `INT` | `NULL`, `FK -> customer.Customers(CustomerID)` *(NULL = Guest)* |
| `GuestName` | `NVARCHAR(100)` | `NULL` *(bị `DENY SELECT` với `role_sys_admin`)* |
| `GuestPhone` | `VARCHAR(15)` | `NOT NULL` *(bị `DENY SELECT` với `role_sys_admin`)* |
| `RecurringPlanID` | `INT` | `NULL`, `FK -> booking.RecurringPlans(RecurringPlanID)` |
| `BookingChannel` | `VARCHAR(15)` | `NOT NULL`, `CHECK IN ('Online','WalkIn','Recurring')` |
| `PaymentTerm` | `VARCHAR(15)` | `NOT NULL DEFAULT 'Prepaid'`, `CHECK IN ('Prepaid','PayLater')` |
| `Status` | `VARCHAR(20)` | `NOT NULL DEFAULT 'PendingPayment'`, `CHECK IN ('PendingPayment','Confirmed','CheckedIn','Completed','Cancelled','Expired')` |
| `HoldExpiresAt` | `DATETIME2(0)` | `NULL` *(set +15 phút khi `PendingPayment`)* |
| `TotalCourtAmount` | `DECIMAL(14,0)` | `NOT NULL DEFAULT 0`, `CHECK (>= 0)` *(đồng bộ bằng Trigger/SP)* |
| `NeedsReassignment` | `BIT` | `NOT NULL DEFAULT 0` *(cờ báo bị ảnh hưởng bảo trì)* |
| `Note` | `NVARCHAR(500)` | `NULL` |
| `CreatedByStaffID` | `INT` | `NULL`, `FK -> org.StaffUsers(StaffID)` |
| `CreatedAt` | `DATETIME2(0)` | `NOT NULL DEFAULT SYSDATETIME()` |
| `UpdatedAt` | `DATETIME2(0)` | `NOT NULL DEFAULT SYSDATETIME()` |

#### 20. `booking.BookingSlots` *(Bảng khóa slot chống đặt trùng + Price Snapshot)*
| Cột | Kiểu dữ liệu | Ràng buộc / Ghi chú |
|---|---|---|
| `BookingSlotID` | `INT IDENTITY(1,1)` | `PK` |
| `BookingID` | `INT` | `NOT NULL`, `FK -> booking.Bookings(BookingID) ON DELETE NO ACTION` |
| `CourtID` | `INT` | `NOT NULL`, `FK -> org.Courts(CourtID) ON DELETE NO ACTION` |
| `PlayDate` | `DATE` | `NOT NULL` |
| `SlotID` | `INT` | `NOT NULL`, `FK -> org.TimeSlots(SlotID) ON DELETE NO ACTION` |
| `UnitPrice` | `DECIMAL(12,0)` | `NOT NULL`, `CHECK (UnitPrice >= 0)` ***(Price Snapshot!)*** |
| `SlotStatus` | `VARCHAR(15)` | `NOT NULL DEFAULT 'Held'`, `CHECK IN ('Held','Booked','Released')` |
| `CreatedAt` | `DATETIME2(0)` | `NOT NULL DEFAULT SYSDATETIME()` |
| *(Filtered Unique Index)* | `UX` | **`UX_BookingSlots_NoDoubleBook`** ON `(CourtID, PlayDate, SlotID)` **`WHERE SlotStatus IN ('Held', 'Booked')`** |

#### 21. `booking.VoucherUsages` *(M:N Tracking)*
- `VoucherUsageID INT IDENTITY(1,1) PK`, `VoucherID INT NOT NULL FK -> booking.Vouchers`, `CustomerID INT NULL FK -> customer.Customers`, `GuestPhone VARCHAR(15) NOT NULL`, `BookingID INT UNIQUE NOT NULL FK -> booking.Bookings`, `DiscountApplied DECIMAL(12,0) NOT NULL CHECK (>= 0)`, `UsedAt DATETIME2(0) NOT NULL DEFAULT SYSDATETIME()`.

#### 22. `booking.Invoices` *(Chứa 2 Computed Columns `PERSISTED`)*
| Cột | Kiểu dữ liệu | Ràng buộc / Ghi chú |
|---|---|---|
| `InvoiceID` | `INT IDENTITY(1,1)` | `PK` |
| `InvoiceCode` | `VARCHAR(25)` | `NOT NULL UNIQUE` (vd: `INV-20261219-0001`) |
| `BookingID` | `INT` | `NOT NULL UNIQUE`, `FK -> booking.Bookings(BookingID)` |
| `BranchID` | `INT` | `NOT NULL`, `FK -> org.Branches(BranchID)` |
| `InvoiceDate` | `DATE` | `NOT NULL DEFAULT CAST(SYSDATETIME() AS DATE)` *(hỗ trợ Indexed View)* |
| `CourtSubtotal` | `DECIMAL(14,0)` | `NOT NULL DEFAULT 0`, `CHECK (>= 0)` |
| `PosSubtotal` | `DECIMAL(14,0)` | `NOT NULL DEFAULT 0`, `CHECK (>= 0)` |
| `RentalSubtotal` | `DECIMAL(14,0)` | `NOT NULL DEFAULT 0`, `CHECK (>= 0)` |
| `MemberDiscount` | `DECIMAL(14,0)` | `NOT NULL DEFAULT 0`, `CHECK (>= 0)` |
| `VoucherDiscount` | `DECIMAL(14,0)` | `NOT NULL DEFAULT 0`, `CHECK (>= 0)` |
| `RecurringDiscount` | `DECIMAL(14,0)` | `NOT NULL DEFAULT 0`, `CHECK (>= 0)` |
| `TotalDiscount` | `AS (MemberDiscount + VoucherDiscount + RecurringDiscount) PERSISTED` | **Computed Column** |
| `FinalAmount` | `AS (CASE WHEN (CourtSubtotal + PosSubtotal + RentalSubtotal - MemberDiscount - VoucherDiscount - RecurringDiscount) < 0 THEN CAST(0 AS DECIMAL(14,0)) ELSE (CourtSubtotal + PosSubtotal + RentalSubtotal - MemberDiscount - VoucherDiscount - RecurringDiscount) END) PERSISTED` | **Computed Column** |
| `PaidAmount` | `DECIMAL(14,0)` | `NOT NULL DEFAULT 0`, `CHECK (>= 0)` |
| `PaymentStatus` | `VARCHAR(20)` | `NOT NULL DEFAULT 'Unpaid'`, `CHECK IN ('Unpaid','PartiallyPaid','Paid','Refunded')` |
| `CreatedAt` | `DATETIME2(0)` | `NOT NULL DEFAULT SYSDATETIME()` |
| `UpdatedAt` | `DATETIME2(0)` | `NOT NULL DEFAULT SYSDATETIME()` |

#### 23. `booking.Payments`
- `PaymentID INT IDENTITY(1,1) PK`, `InvoiceID INT NOT NULL FK -> booking.Invoices`, `TransactionType VARCHAR(15) NOT NULL CHECK IN ('Payment','Refund')`, `PaymentMethod VARCHAR(20) NOT NULL CHECK IN ('Cash','BankTransfer','Wallet')`, `Amount DECIMAL(14,0) NOT NULL CHECK (Amount > 0)`, `Status VARCHAR(25) NOT NULL DEFAULT 'Completed' CHECK IN ('Completed','PendingBankTransfer','Failed')`, `TransactionRef VARCHAR(60) NULL`, `ProcessedByStaffID INT NULL FK -> org.StaffUsers`, `PaidAt DATETIME2(0) NOT NULL DEFAULT SYSDATETIME()`.

---

### 3.4 Schema `pos` (3 bảng) & Schema `audit` (1 bảng)

#### 24. `pos.Products`
- `ProductID INT IDENTITY(1,1) PK`, `BranchID INT NOT NULL FK -> org.Branches`, `SKU VARCHAR(30) NOT NULL`, `ProductName NVARCHAR(120) NOT NULL`, `Category VARCHAR(20) NOT NULL CHECK IN ('Beverage','Shuttlecock','Accessory','RentalGear')`, `ItemKind VARCHAR(15) NOT NULL CHECK IN ('Consumable','Rental')`, `UnitPrice DECIMAL(12,0) NOT NULL CHECK (>= 0)`, `StockQuantity INT NOT NULL DEFAULT 0 CHECK (StockQuantity >= 0)`, `ReorderLevel INT NOT NULL DEFAULT 10 CHECK (>= 0)`, `IsActive BIT NOT NULL DEFAULT 1`, `IsDeleted BIT NOT NULL DEFAULT 0`, `UNIQUE (BranchID, SKU)`.

#### 25. `pos.InvoiceProductItems` *(M:N + Computed Column `PERSISTED`)*
- `InvoiceItemID INT IDENTITY(1,1) PK`, `InvoiceID INT NOT NULL FK -> booking.Invoices`, `ProductID INT NOT NULL FK -> pos.Products`, `Quantity INT NOT NULL CHECK (Quantity > 0)`, `UnitPrice DECIMAL(12,0) NOT NULL CHECK (>= 0)`, `LineTotal AS (CAST(Quantity AS DECIMAL(14,0)) * UnitPrice) PERSISTED`, `AddedByStaffID INT NULL FK -> org.StaffUsers`, `AddedAt DATETIME2(0) NOT NULL DEFAULT SYSDATETIME()`.

#### 26. `pos.EquipmentRentals` *(Computed Column `PERSISTED`)*
- `RentalID INT IDENTITY(1,1) PK`, `InvoiceID INT NOT NULL FK -> booking.Invoices`, `ProductID INT NOT NULL FK -> pos.Products`, `Quantity INT NOT NULL CHECK (Quantity > 0)`, `RentalUnitFee DECIMAL(12,0) NOT NULL CHECK (>= 0)`, `DamageFee DECIMAL(12,0) NOT NULL DEFAULT 0 CHECK (>= 0)`, `TotalRentalFee AS (CAST(Quantity AS DECIMAL(14,0)) * RentalUnitFee + DamageFee) PERSISTED`, `RentalStatus VARCHAR(15) NOT NULL DEFAULT 'Rented' CHECK IN ('Rented','Returned','Damaged')`, `RentedAt DATETIME2(0) NOT NULL DEFAULT SYSDATETIME()`, `ReturnedAt DATETIME2(0) NULL`.

#### 27. `audit.AuditLogs`
- `AuditLogID BIGINT IDENTITY(1,1) PK`, `TableName VARCHAR(100) NOT NULL`, `RecordID VARCHAR(50) NOT NULL`, `ActionType VARCHAR(20) NOT NULL CHECK IN ('INSERT','UPDATE','DELETE','PRICE_CHANGE','CANCEL','REFUND','REASSIGN','SECURITY')`, `OldValues NVARCHAR(MAX) NULL`, `NewValues NVARCHAR(MAX) NULL`, `ChangedByActor NVARCHAR(100) NOT NULL`, `ChangedAt DATETIME2(0) NOT NULL DEFAULT SYSDATETIME()`.

---

## 4. Chứng minh Chuẩn hóa 1NF → 2NF → 3NF & Phi chuẩn hóa có kiểm soát

1. **1NF (Dạng chuẩn 1):**
   - Mọi thuộc tính đều nguyên tử (atomic). Không lưu danh sách sân hay danh sách khung giờ dạng mảng phẩy trong 1 đơn (tách thành bảng `booking.BookingSlots`); không lưu danh sách tiện ích của sân trong 1 chuỗi (tách thành `org.Amenities` + `org.CourtAmenities`); không lưu danh sách nước uống bán kèm trong 1 chuỗi (tách thành `pos.InvoiceProductItems`).
   - *(Lưu ý ngoại lệ nhẹ có chủ đích: `DaysOfWeekCsv` trong `booking.RecurringPlans` chỉ là cấu hình mặt nạ thứ trong tuần dùng làm tham số sinh lịch, tương đương bitmask; toàn bộ ngày phát sinh thực tế được chuẩn hóa thành từng dòng `Bookings` & `BookingSlots` riêng biệt).*
2. **2NF (Dạng chuẩn 2):**
   - Mọi bảng khóa chính đơn (`INT IDENTITY`) đương nhiên không có phụ thuộc hàm bộ phận.
   - Bảng khóa chính tổ hợp duy nhất `org.CourtAmenities(CourtID, AmenityID)` không có thuộc tính không khóa nào phụ thuộc bộ phận.
3. **3NF (Dạng chuẩn 3 — Loại bỏ phụ thuộc bắc cầu):**
   - Thông tin chi nhánh (`BranchName`, `Address`, `Latitude`) không lặp lại trong `Courts` hay `Bookings` → tách về `org.Branches`.
   - Thông tin hạng thành viên (`DiscountPercent`, `AllowPayLater`, `MaxUnpaidBookings`) không lưu trực tiếp trên từng dòng `Customers` → tách về `customer.MembershipTiers` (`CustomerID → TierID → DiscountPercent`).
   - Giờ bắt đầu/kết thúc & `TimeBand` không lặp lại trên hàng triệu dòng `BookingSlots` → tách về `org.TimeSlots` (`SlotID → StartTime, EndTime, TimeBand`).
   - Thông tin sản phẩm (`ProductName`, `Category`) tách về `pos.Products`; riêng `UnitPrice` lưu tại `BookingSlots` và `InvoiceProductItems` là **Price Snapshot lịch sử theo thời điểm giao dịch** (phụ thuộc vào giao dịch tại thời điểm `t`, KHÔNG phải phụ thuộc bắc cầu vào bảng giá hiện tại).
4. **Phi chuẩn hóa có kiểm soát (Controlled Denormalization — giải trình trên slide):**
   - Các cột tổng hợp `Bookings.TotalCourtAmount`, `Invoices.CourtSubtotal/PosSubtotal/RentalSubtotal/PaidAmount`, `Customers.TotalSpent/LoyaltyPoints/WalletBalance`, `Vouchers.UsedCount` được giữ lại để truy vấn màn hình khách & Dashboard đạt O(1) thay vì quét lại hàng trăm nghìn dòng chi tiết, **VÀ** được bảo vệ nhất quán tuyệt đối bằng **Triggers + Stored Procedures trong cùng Transaction**.

---

## 5. Chiến lược Indexing & So sánh B-Tree vs Hash Index

### 5.1 Danh sách Index triển khai thực tế (`db/02_constraints_and_indexes.sql`)

| Tên Index | Bảng | Loại Index | Cột khóa + `INCLUDE` + `WHERE` | Truy vấn được tối ưu |
|---|---|---|---|---|
| `PK_*` (27 indexes) | Toàn bộ 27 bảng | **Clustered B-Tree** | `<Table>ID` | Point lookup & JOIN khóa chính |
| `UX_BookingSlots_NoDoubleBook` | `booking.BookingSlots` | **Filtered Unique Non-Clustered B-Tree** | `(CourtID, PlayDate, SlotID)` `WHERE SlotStatus IN ('Held','Booked')` | **Chặn double-booking ở tầng vật lý** + kiểm tra nhanh slot trống |
| `IX_BookingSlots_DateStatus_Cover` | `booking.BookingSlots` | **Covering Non-Clustered B-Tree** | `(PlayDate, SlotStatus, CourtID)` `INCLUDE (SlotID, BookingID, UnitPrice)` | Render lưới đặt sân cả ngày không cần Key Lookup! |
| `IX_Bookings_BranchStatusDate` | `booking.Bookings` | **Composite Non-Clustered B-Tree** | `(BranchID, Status, CreatedAt DESC)` `INCLUDE (BookingCode, CustomerID, GuestPhone, TotalCourtAmount)` | Staff Live Board & lọc đơn theo chi nhánh |
| `IX_Bookings_GuestPhone` | `booking.Bookings` | **Non-Clustered B-Tree** | `(GuestPhone, CreatedAt DESC)` `INCLUDE (BookingCode, BranchID, Status, TotalCourtAmount)` | Guest tra cứu lịch đặt nhanh chỉ bằng SĐT |
| `IX_Bookings_PendingHold` | `booking.Bookings` | **Filtered Non-Clustered B-Tree** | `(HoldExpiresAt)` `WHERE Status = 'PendingPayment'` | SP `usp_ExpireUnpaidBookings` quét siêu nhanh chỉ các đơn đang chờ thanh toán! |
| `IX_Invoices_BranchDate_Cover` | `booking.Invoices` | **Covering Non-Clustered B-Tree** | `(BranchID, PaymentStatus, InvoiceDate)` `INCLUDE (CourtSubtotal, PosSubtotal, RentalSubtotal, FinalAmount)` | Báo cáo doanh thu & Window Functions |
| `IX_Payments_InvoicePaidAt` | `booking.Payments` | **Non-Clustered B-Tree** | `(InvoiceID, TransactionType, Status)` `INCLUDE (Amount, PaymentMethod, PaidAt)` | Đối soát thanh toán & hoàn tiền |
| `IX_Customers_TierSpent` | `customer.Customers` | **Non-Clustered B-Tree** | `(TierID, TotalSpent DESC)` `INCLUDE (FullName, LoyaltyPoints)` | Xếp hạng khách hàng VIP |
| `CIX_vw_BranchDailyRevenue` | `analytics.vw_BranchDailyRevenue_Indexed` | **Unique Clustered Index on Indexed View** | `(BranchID, InvoiceDate)` | Tăng tốc đột biến Dashboard doanh thu theo ngày/tháng |

### 5.2 So sánh B-Tree Index vs Hash Index (đưa vào Slide & Báo cáo)
- **B-Tree Index** (mặc định trên đĩa của SQL Server): Cấu trúc cây cân bằng hỗ trợ tốt cả tìm kiếm chính xác (`=`), khoảng (`BETWEEN`, `>=`, `<=` — như `PlayDate BETWEEN @From AND @To`), sắp xếp (`ORDER BY`) và tìm tiền tố (`LIKE 'SS-%'`).
- **Hash Index** (trong SQL Server chỉ khả dụng trên **In-Memory OLTP** tables với `BUCKET_COUNT`): Truy cập O(1) chỉ cho so sánh bằng chính xác (`=`) trên toàn bộ khóa, KHÔNG hỗ trợ range scan (`BETWEEN`) hay `ORDER BY`, và đòi hỏi filegroup `MEMORY_OPTIMIZED_DATA`. Do bảng đặt sân truy vấn dày đặc theo khoảng ngày (`PlayDate BETWEEN ...`) và chạy trên SQL Server Express Edition, **B-Tree + Filtered Index + Covering Index** là lựa chọn tối ưu trong thực tế.

---

## 6. Đặc tả User-Defined Functions & Table Variables (`db/03_functions.sql`)

| Tên đối tượng | Loại | Tham số | Logic & Kiến thức DB áp dụng |
|---|---|---|---|
| `org.fn_GetDayCategory` | **Scalar Function** | `@BranchID INT, @PlayDate DATE` | Trả về `'Holiday'` nếu `@PlayDate` có trong `org.Holidays`, `'Weekend'` nếu T7/CN, ngược lại `'Weekday'`. Dùng `DATEPART(WEEKDAY, ...)`. |
| `org.fn_GetSlotUnitPrice` | **Scalar Function** | `@BranchID INT, @CourtType VARCHAR(20), @PlayDate DATE, @SlotID INT` | Tra giá 1 slot 30p trong `org.PricingRules` dựa trên `fn_GetDayCategory` và `org.TimeSlots.TimeBand`. |
| `booking.fn_CalculateRefundRate` | **Scalar Function** | `@EarliestPlayDateTime DATETIME2, @CancelTime DATETIME2, @IsMaintenanceCancel BIT` | Dùng `DATEDIFF(HOUR, ...)` + `CASE`: bảo trì → `1.00`, `>=24h` → `1.00`, `6..23h` → `0.50`, `<6h` → `0.00`. |
| `booking.fn_GetAvailableSlots` | **Inline TVF** | `@BranchID INT, @PlayDate DATE` | Dùng phép tập hợp **`EXCEPT`**: `(Tất cả cặp CourtID × SlotID trong BranchOperatingHours)` **`EXCEPT`** `(Slot đang Held/Booked chưa hết hạn)` **`EXCEPT`** `(Slot đang CourtMaintenance Active)`! |
| `booking.fn_GetCommonFreeSlots` | **Inline TVF** | `@CourtID1 INT, @CourtID2 INT, @PlayDate DATE` | Dùng phép tập hợp **`INTERSECT`** tìm các khung giờ mà **cả 2 sân đều cùng trống** để đặt nhóm nhiều sân song song! |
| `booking.fn_ExpandRecurringDates` | **Multi-statement TVF** (dùng **Table Variable `@Dates TABLE`**) | `@StartDate DATE, @EndDate DATE, @DaysOfWeekCsv VARCHAR(20)` | Khai báo `DECLARE @Dates TABLE (PlayDate DATE PRIMARY KEY, IsoDayOfWeek INT)` và lặp sinh các ngày khớp thứ trong tuần (`DATEADD(DAY, 1, ...)`) tối đa 90 ngày. |

---

## 7. Đặc tả Views & Indexed View (`db/04_views.sql` & `db/04b_views_reporting_c.sql`)

### 7.1 Core Views (Lead — `db/04_views.sql`)
1. **`analytics.vw_BranchDailyRevenue_Indexed` (`WITH SCHEMABINDING` + `UNIQUE CLUSTERED INDEX`):**
   - Tổng hợp theo `(i.BranchID, i.InvoiceDate)` từ `booking.Invoices` (chỉ lọc `PaymentStatus = 'Paid'`): `COUNT_BIG(*) AS PaidInvoiceCount`, `SUM(i.CourtSubtotal) AS TotalCourtRevenue`, `SUM(i.PosSubtotal) AS TotalPosRevenue`, `SUM(i.RentalSubtotal) AS TotalRentalRevenue`, `SUM(i.FinalAmount) AS TotalNetRevenue`.
   - Truy vấn luôn kèm `WITH (NOEXPAND)`.
2. **`analytics.vw_UnifiedCashflow` (Dùng `UNION ALL`):**
   - Hợp nhất 3 nguồn dòng tiền theo chi nhánh & ngày: `'Court'` (từ `BookingSlots`), `'POS'` (từ `InvoiceProductItems`), `'Rental'` (từ `EquipmentRentals`).
3. **`analytics.vw_DailyCourtSchedule`:**
   - Kết nối `Branches`, `Courts`, `TimeSlots`, `BookingSlots`, `Bookings`, `CourtMaintenance` phục vụ render nhanh Lưới sân & Staff Live Board.
4. **`analytics.vw_PeakHourStats`:**
   - Thống kê mật độ đặt theo `BranchID`, `TimeBand`, `SlotID` để tính tỷ lệ lấp đầy giờ vàng vs giờ thấp điểm.
5. **`analytics.vw_BranchRatings`:**
   - Điểm trung bình sao (`AVG(CAST(Rating AS DECIMAL(3,2)))`), tổng số đánh giá theo từng chi nhánh (hiển thị ngay trên popup Bản đồ Leaflet).

### 7.2 Reporting Views tách riêng cho Thành viên C (`db/04b_views_reporting_c.sql`)
6. **`analytics.vw_BranchCourtCatalog`:** Danh sách sân đang hoạt động kèm tên chi nhánh, loại sân, mặt sân, tiện ích tổng hợp (`STRING_AGG`) và giá thấp nhất/cao nhất.
7. **`analytics.vw_CustomerBookingHistory`:** Lịch sử đặt sân tổng hợp của từng khách hàng (`CustomerID`, `BookingCode`, `BranchName`, `PlayDate`, số slot, tổng tiền, trạng thái thanh toán).
8. **`analytics.vw_LowStockAlert`:** Danh sách sản phẩm POS có `StockQuantity <= ReorderLevel` cần nhập kho.

---

## 8. Đặc tả 11 Stored Procedures lõi & Concurrency Control (`db/05_stored_procedures.sql`)

Mọi SP ghi dữ liệu đều bật `SET NOCOUNT ON; SET XACT_ABORT ON;`, bọc trong `BEGIN TRY ... BEGIN TRAN ... COMMIT TRAN ... END TRY BEGIN CATCH IF @@TRANCOUNT > 0 ROLLBACK TRAN; THROW; END CATCH`, và chuẩn hóa mã lỗi `50001..50020`:

| # | Tên Stored Procedure | Tham số chính | Logic & Concurrency / SQL Features |
|---|---|---|---|
| 1 | `booking.usp_ExpireUnpaidBookings` | *(none)* | Quét `booking.Bookings` có `Status = 'PendingPayment' AND HoldExpiresAt < SYSDATETIME()`, chuyển `Status = 'Expired'` và cập nhật `BookingSlots.SlotStatus = 'Released'`. |
| 2 | `booking.usp_CreateBooking` | `@BranchID, @CustomerID, @GuestName, @GuestPhone, @BookingChannel, @PaymentTerm, @VoucherCode, @SlotsJson NVARCHAR(MAX), @CreatedByStaffID` | **CRITICAL CONCURRENCY SP:**<br>1. Gọi `usp_ExpireUnpaidBookings`.<br>2. Parse `@SlotsJson` vào **Table Variable `@RequestedSlots TABLE (CourtID INT, PlayDate DATE, SlotID INT, UnitPrice DECIMAL(12,0))`**.<br>3. Kiểm tra quy tắc: cùng 1 `PlayDate` không xuyên nửa đêm, nằm trong `BranchOperatingHours`, không trong quá khứ, không trùng `CourtMaintenance Active`.<br>4. Nếu `PaymentTerm = 'PayLater'`: kiểm tra Customer thuộc Gold/Platinum và số đơn PayLater chưa trả `< MaxUnpaidBookings`.<br>5. **Concurrency Lock:** `EXEC sp_getapplock` theo khóa tài nguyên hoặc đọc `BookingSlots WITH (UPDLOCK, HOLDLOCK)` + Insert vào `booking.BookingSlots` (chặn lớp 2 bằng `UX_BookingSlots_NoDoubleBook`; bắt lỗi `2601`/`2627` → `THROW 50001, 'SLOT_ALREADY_BOOKED', 1`).<br>6. Tính giá từng slot bằng `org.fn_GetSlotUnitPrice`, áp `MemberDiscount` + `VoucherDiscount`, tạo `Bookings` (`BookingCode`) + `Invoices` (`InvoiceCode`). |
| 3 | `booking.usp_ConfirmBookingPayment` | `@BookingID, @PaymentMethod, @ProcessedByStaffID` | Kiểm tra chưa hết hạn `HoldExpiresAt` (nếu quá hạn → expire & `THROW 50002, 'BOOKING_HOLD_EXPIRED', 1`). Nếu `PaymentMethod = 'Cash'` bắt buộc `@ProcessedByStaffID IS NOT NULL`. Nếu `PaymentMethod = 'Wallet'` trừ `WalletBalance` với `UPDLOCK` (chặn số dư âm `50003`) + ghi `WalletTransactions`. Ghi `Payments`, đổi `Invoices.PaymentStatus = 'Paid'`, đổi `Bookings.Status = 'Confirmed'`, `BookingSlots.SlotStatus = 'Booked'`, tạo `Notification`. |
| 4 | `booking.usp_CancelBooking` | `@BookingID, @CancelledByActor, @IsMaintenanceCancel BIT, @Reason NVARCHAR(255)` | Dùng `booking.fn_CalculateRefundRate` tính tỷ lệ hoàn (`100%`/`50%`/`0%`). Chuyển `Bookings.Status = 'Cancelled'`, `BookingSlots.SlotStatus = 'Released'`. Nếu đã trả tiền & `RefundAmount > 0`: hoàn tự động vào `WalletBalance` + `WalletTransactions` (nếu có `CustomerID`) hoặc tạo `Payments(Refund, PendingBankTransfer)` (nếu Guest). Ghi `AuditLogs` & `Notification`. |
| 5 | `booking.usp_RescheduleBooking` | `@BookingID, @NewSlotsJson NVARCHAR(MAX), @Actor NVARCHAR(100)` | Trong 1 Transaction: kiểm tra cách giờ chơi `>= 6h` (hoặc Staff), nhả slot cũ (`Released`), khóa slot mới (`Booked`) kèm chống trùng, tính chênh lệch tiền mới vs cũ, cập nhật `Invoices` & tự động thu thêm/hoàn chênh vào Ví nếu có. |
| 6 | `booking.usp_CreateRecurringBooking` | `@BranchID, @CustomerID, @GuestName, @GuestPhone, @CourtID, @DaysOfWeekCsv, @StartDate, @EndDate, @StartSlotID, @EndSlotID, @SkipConflicts BIT` | Dùng `booking.fn_ExpandRecurringDates` sinh danh sách ngày; lọc bỏ ngày trùng (nếu `@SkipConflicts = 1`), tạo `RecurringPlans` + tạo từng `Booking`/`BookingSlots`/`Invoice` với `RecurringDiscount = 5%`. Trả về bảng tổng hợp ngày tạo thành công & ngày bị bỏ qua! |
| 7 | `org.usp_CreateMaintenanceAndDetectConflicts` | `@CourtID, @MaintenanceDate, @StartSlotID, @EndSlotID, @Reason, @StaffID` | Phát hiện mọi booking trùng khung bảo trì. Nếu 0 trùng → tạo `Status = 'Active'`. Nếu có trùng → tạo `Status = 'PendingConflict'`, đánh dấu `NeedsReassignment = 1`, gửi `Notification` và trả về 2 result sets: (1) danh sách đơn trùng, (2) danh sách sân trống thay thế cùng chi nhánh/giờ! |
| 8 | `booking.usp_ReassignCourtForMaintenance` | `@BookingID, @OldCourtID, @NewCourtID, @PlayDate, @Actor` | Đổi `CourtID` trên `BookingSlots` trong 1 Transaction (chống trùng sân mới), **giữ nguyên `UnitPrice` cũ** (miễn phí nâng hạng), xóa cờ `NeedsReassignment`, tự kích hoạt `CourtMaintenance` sang `'Active'` nếu đã hết xung đột, ghi `AuditLogs` & `Notification`. |
| 9 | `pos.usp_CheckoutAndCompleteBooking` | `@BookingID, @PaymentMethod, @StaffID` | Kiểm tra chưa còn dụng cụ thuê đang ở trạng thái `'Rented'`, thu phần còn thiếu (`FinalAmount - PaidAmount` từ POS/Rental/PayLater), ghi `Payments`, chuyển `Invoices.PaymentStatus = 'Paid'`, `Bookings.Status = 'Completed'`. |
| 10 | `customer.usp_TopUpWallet` | `@CustomerID, @Amount, @StaffID, @Note` | Transaction cộng `WalletBalance` + ghi `WalletTransactions(TopUp, BalanceBefore, BalanceAfter)`. |
| 11 | `analytics.usp_GetManagerAnalytics` | `@BranchID INT NULL, @FromDate DATE, @ToDate DATE` | **ANALYTICS SHOWCASE SP** trả về 4 Result Sets dùng trọn bộ giáo trình Window Functions & Thống kê:<br>1. **KPI & Thống kê phân bố hóa đơn:** `AVG(FinalAmount)` (Mean), **`PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY FinalAmount)`** (Median), **`VAR(DailyRev)`** (Phương sai), **`STDEV(DailyRev)`** (Độ lệch chuẩn).<br>2. **Mode khung giờ đông nhất:** `TOP 1 WITH TIES` theo từng chi nhánh (Peak Hour Mode).<br>3. **Xếp hạng Sân theo chi nhánh:** dùng **`ROW_NUMBER()`**, **`RANK()`**, **`DENSE_RANK()`** `OVER (PARTITION BY BranchID ORDER BY Revenue DESC)`.<br>4. **Top 10 Khách hàng chi tiêu cao nhất** (dùng `DENSE_RANK()`, chỉ trả về cho Manager — chặn với System Admin). |

---

## 9. Đặc tả 6 Triggers chuẩn Multi-Row (`db/06_triggers.sql`)

Mọi Trigger đều thiết kế **set-based (xử lý được nhiều dòng cùng lúc trong `inserted`/`deleted`)**, không bao giờ giả định chỉ có 1 dòng:

1. **`pos.trg_InvoiceProductItems_AfterInsertUpdateDelete`:**
   - Tính lượng thay đổi tồn kho ròng theo từng `ProductID` từ `inserted` và `deleted`.
   - Kiểm tra nếu bất kỳ sản phẩm nào không đủ tồn kho (`StockQuantity < Delta`) → `ROLLBACK TRAN; THROW 50010, 'INSUFFICIENT_STOCK', 1;`.
   - Cập nhật trừ/hoàn `pos.Products.StockQuantity` và đồng bộ lại `booking.Invoices.PosSubtotal`.
2. **`pos.trg_EquipmentRentals_AfterChange`:**
   - Cập nhật tồn kho dụng cụ cho thuê khi thuê (`Rented` → trừ kho) / trả nguyên vẹn (`Returned` → cộng lại kho) và đồng bộ lại `booking.Invoices.RentalSubtotal`.
3. **`booking.trg_BookingSlots_SyncCourtAmount`:**
   - Sau `INSERT/UPDATE/DELETE` trên `booking.BookingSlots`, đồng bộ tự động `Bookings.TotalCourtAmount` và `Invoices.CourtSubtotal` theo tổng `UnitPrice` các slot không phải `'Released'`.
4. **`booking.trg_Payments_UpdateLoyaltyAndTier`:**
   - Khi có `Payments` mới ở trạng thái `Completed` (`TransactionType = 'Payment'`): cộng `Invoices.PaidAmount`, cập nhật `PaymentStatus`, đồng thời với khách có `CustomerID` tự động cộng `TotalSpent`, cộng `LoyaltyPoints = FLOOR(Amount / 10000)`, tự xét nâng `TierID` theo `customer.MembershipTiers`, và tự insert `Notification('TierUpgraded')` nếu vừa lên hạng!
5. **`audit.trg_PricingRules_Audit`:**
   - Ghi nhận mọi thay đổi giá trên `org.PricingRules` vào `audit.AuditLogs` (`ActionType = 'PRICE_CHANGE'`, lưu JSON `OldValues` / `NewValues`, không có PII).
6. **`org.trg_Courts_PreventHardDelete`:**
   - `INSTEAD OF DELETE` trên `org.Courts`: nếu sân đã từng có bất kỳ dòng nào trong `booking.BookingSlots`, chặn xóa cứng (`THROW 50011, 'CANNOT_HARD_DELETE_COURT_WITH_BOOKINGS', 1`) và hướng dẫn dùng Soft Delete (`IsDeleted = 1`).

---

## 10. Bảo mật SQL Server: Mô hình Schema + Role + `GRANT / DENY / REVOKE` (`db/07_security_roles.sql`)

Tạo 4 Database Roles tương ứng 4 nhóm người dùng và 4 Database Users `WITHOUT LOGIN` để demo tức thì trong SSMS bằng `EXECUTE AS USER`:

| SQL Role | Demo User | `GRANT` chính | `DENY` / `REVOKE` nổi bật |
|---|---|---|---|
| `role_customer` | `user_customer_demo` | `SELECT` trên `org` (trừ `StaffUsers`), `EXECUTE` trên `usp_CreateBooking`, `usp_CancelBooking`, `usp_ConfirmBookingPayment`, `usp_TopUpWallet` | `DENY INSERT, UPDATE, DELETE` trực tiếp lên mọi bảng nghiệp vụ (chỉ ghi qua SP!); `DENY SELECT ON org.StaffUsers`; `DENY SELECT ON audit.AuditLogs` |
| `role_staff` | `user_staff_demo` | `SELECT` trên `org`, `booking`, `pos`, `customer.Customers`; `EXECUTE` các SP đặt sân, check-in, POS, checkout | `DENY UPDATE, DELETE ON org.PricingRules`; `DENY DELETE ON booking.Invoices`; `DENY SELECT ON audit.AuditLogs` |
| `role_manager` | `user_manager_demo` | `SELECT, INSERT, UPDATE` trên `org.Courts`, `org.PricingRules`, `org.CourtMaintenance`, `pos.Products`, `booking.Vouchers`; `SELECT, EXECUTE` trên `analytics` | `DENY DELETE ON booking.Bookings`; `DENY DELETE ON booking.Payments` |
| `role_sys_admin` | `user_sys_admin_demo` | `SELECT, INSERT, UPDATE` trên `org.Branches`, `org.BranchOperatingHours`, `org.StaffUsers`, `org.SystemSettings`, `org.Holidays`; `SELECT` trên `audit.AuditLogs` | **`DENY SELECT, INSERT, UPDATE, DELETE ON SCHEMA::customer`!**<br>**`DENY SELECT (GuestName, GuestPhone) ON booking.Bookings`!** |

Script `07_security_roles.sql` còn kèm 1 ví dụ minh họa `REVOKE` (cấp thử quyền đọc tạm cho `role_staff` trên `analytics.vw_PeakHourStats` rồi `REVOKE SELECT`) và đoạn test kiểm chứng:
```sql
EXECUTE AS USER = 'user_sys_admin_demo';
SELECT * FROM org.Branches;          -- THÀNH CÔNG
SELECT * FROM audit.AuditLogs;       -- THÀNH CÔNG
SELECT * FROM customer.Customers;    -- BỊ TỪ CHỐI: SELECT permission denied!
SELECT GuestPhone FROM booking.Bookings; -- BỊ TỪ CHỐI: SELECT permission denied on column 'GuestPhone'!
REVERT;
```

---

## 11. Kế hoạch Dữ liệu mẫu & Benchmark Hiệu năng (`08a`, `08b`, `09`)

1. **`db/08a_core_seed.sql` (Lead — chạy độc lập 100%):**
   - 3 Chi nhánh (`HN-HBT`, `HN-CG`, `HCM-Q7`) với tọa độ thực, giờ hoạt động T2–T6 & T7–CN.
   - 20 Sân (Standard/VIP/Competition, PVC/Wood/Cement), 6 Tiện ích (`Amenities`) + `CourtAmenities`.
   - 36 `TimeSlots` (`05:00`..`23:00`), 6 `Holidays` Việt Nam, đầy đủ ma trận `PricingRules` (3 branches × 3 types × 3 day categories × 4 time bands = 108 rules).
   - 4 `MembershipTiers` (`Bronze`, `Silver`, `Gold`, `Platinum`), 6 `StaffUsers` (1 Admin, 2 Managers, 3 Staffs cho 3 chi nhánh), 5 `Customers` mẫu (đủ 4 hạng + số dư ví để test ngay), 12 `Products` POS (nước, cầu, vợt thuê), 4 `Vouchers`, và ~15 `Bookings`/`Invoices`/`Payments`/`Reviews` mẫu đa dạng trạng thái.
2. **`db/08b_extra_sample_data.sql` (Thành viên B — bổ sung an toàn, idempotent):**
   - Bổ sung thêm sản phẩm POS, khách hàng, đánh giá và voucher theo khuôn mẫu có sẵn.
3. **`db/09_benchmark_50k.sql` (Lead — Benchmark Execution Plan cho Báo cáo/Slide):**
   - Sinh nhanh **50.000 `Bookings` + ~100.000 `BookingSlots` + 50.000 `Invoices`** bằng `CROSS JOIN` / tally table trong vài giây.
   - Chạy 3 truy vấn trọng điểm với `SET STATISTICS IO, TIME ON` ở 2 trạng thái: **Trước khi tạo Index (Table/Clustered Index Scan)** vs **Sau khi tạo Covering/Filtered Index & Indexed View `WITH (NOEXPAND)` (Index Seek)** → ghi nhận chênh lệch `logical reads` (giảm hàng chục lần) đưa vào slide bảo vệ!
