# ShuttleSlot — ERD & Relational Schema (6 Schemas / 27 Tables)

> **Database:** `ShuttleSlotDB` (Microsoft SQL Server 2022 / 2025 Express — `.\SQLEXPRESS`)  
> **Nguồn chân lý:** Đồng bộ 100% theo `db/01_schemas_and_tables.sql`, `db/02_constraints_and_indexes.sql`, `db/04_views.sql`, `db/04b_views_reporting_c.sql`, và `db/06_triggers.sql`.  
> **Biên chế đối tượng:** **6 Schemas** · **27 bảng vật lý** (+ 1 Temporal History Table `org.PricingRulesHistory`) · **1 Indexed View** · **9 Views báo cáo/nghiệp vụ** · **5 Computed Columns (`PERSISTED`)** · **6 Multi-Row Triggers**.

---

## 1. Tổng quan Kiến trúc 6 Schema & Biên giới bảo mật PII

| Schema | Số bảng vật lý | Mục đích nghiệp vụ | Quyền của `role_sys_admin` |
|---|---:|---|---|
| `org` | **11** *(+1 History)* | Chi nhánh, giờ mở cửa, sân, tiện ích, khung giờ, ngày lễ, bảng giá động (Temporal), nhân sự, bảo trì, cấu hình | `GRANT SELECT, INSERT, UPDATE` |
| `customer` | **5** | Hạng thành viên, hồ sơ PII khách hàng, giao dịch ví, thông báo, đánh giá sân | **`DENY SELECT, INSERT, UPDATE, DELETE` toàn bộ schema** |
| `booking` | **7** | Voucher, lịch cố định, đơn đặt sân, slot khóa chống trùng, lịch sử dùng voucher, hóa đơn, thanh toán | **`DENY SELECT (GuestName, GuestPhone)`** trên `booking.Bookings` |
| `pos` | **3** | Danh mục sản phẩm/dụng cụ thuê, chi tiết bán POS, theo dõi mượn/trả dụng cụ | `GRANT SELECT` |
| `audit` | **1** | Nhật ký thay đổi hệ thống (tuyệt đối không lưu PII khách) | `GRANT SELECT` |
| `analytics` | **0** *(Views/SPs)* | 1 Indexed View (`WITH SCHEMABINDING`), 4 Core Views, 5 Reporting Views (Thành viên C), SP phân tích | `GRANT SELECT, EXECUTE` (chỉ đối tượng phi-PII) |
| **Tổng cộng** | **27 bảng** | | |

---

## 2. Sơ đồ ERD (Tách theo nhóm Schema để dễ trình bày)

### 2.1 Sơ đồ tổng quan liên kết toàn hệ thống (27 bảng)

```mermaid
erDiagram
    Branches ||--o{ BranchOperatingHours : "has"
    Branches ||--o{ Courts : "contains"
    Branches ||--o{ PricingRules : "defines"
    Branches ||--o{ StaffUsers : "employs"
    Branches ||--o{ Products : "stocks"
    Branches ||--o{ RecurringPlans : "hosts"
    Branches ||--o{ Bookings : "receives"
    Branches ||--o{ Invoices : "issues"
    Branches ||--o{ Reviews : "rated_at"

    Courts ||--o{ CourtAmenities : "has"
    Amenities ||--o{ CourtAmenities : "assigned_to"
    Courts ||--o{ CourtMaintenance : "scheduled"
    Courts ||--o{ RecurringPlans : "reserved_in"
    Courts ||--o{ BookingSlots : "booked_in"
    Courts ||--o{ Reviews : "reviewed_in"

    TimeSlots ||--o{ CourtMaintenance : "range_ref"
    TimeSlots ||--o{ RecurringPlans : "range_ref"
    TimeSlots ||--o{ BookingSlots : "slot_ref"

    StaffUsers ||--o{ CourtMaintenance : "creates"
    StaffUsers ||--o{ SystemSettings : "updates"
    StaffUsers ||--o{ WalletTransactions : "processes"
    StaffUsers ||--o{ Bookings : "creates"
    StaffUsers ||--o{ Payments : "processes"
    StaffUsers ||--o{ InvoiceProductItems : "adds"

    MembershipTiers ||--o{ Customers : "classifies"
    Customers ||--o{ WalletTransactions : "owns"
    Customers ||--o{ Notifications : "receives"
    Customers ||--o{ RecurringPlans : "subscribes"
    Customers ||--o{ Bookings : "places"
    Customers ||--o{ VoucherUsages : "redeems"
    Customers ||--o{ Reviews : "writes"

    Vouchers ||--o{ VoucherUsages : "tracked_in"
    RecurringPlans ||--o{ Bookings : "generates"
    Bookings ||--|{ BookingSlots : "locks"
    Bookings ||--|| Invoices : "billed_by"
    Bookings ||--o| VoucherUsages : "applies"
    Bookings ||--o| Reviews : "rated_by"

    Invoices ||--o{ Payments : "settled_by"
    Invoices ||--o{ InvoiceProductItems : "includes"
    Invoices ||--o{ EquipmentRentals : "rents"

    Products ||--o{ InvoiceProductItems : "sold_in"
    Products ||--o{ EquipmentRentals : "rented_as"
```

### 2.2 Schema `org` (11 bảng + 1 Temporal History)

```mermaid
erDiagram
    Branches {
        int BranchID PK
        varchar BranchCode UK
        nvarchar BranchName
        nvarchar City
        nvarchar Address
        varchar Phone
        decimal Latitude
        decimal Longitude
        bit IsActive
        bit IsDeleted
        datetime2 CreatedAt
        datetime2 DeletedAt
    }
    BranchOperatingHours {
        int OperatingHourID PK
        int BranchID FK
        varchar DayType
        time OpenTime
        time CloseTime
    }
    Courts {
        int CourtID PK
        int BranchID FK
        varchar CourtCode
        nvarchar CourtName
        varchar CourtType
        varchar SurfaceType
        nvarchar Zone
        bit IsIndoor
        bit HasAC
        varchar Status
        bit IsDeleted
        datetime2 CreatedAt
        datetime2 DeletedAt
    }
    Amenities {
        int AmenityID PK
        nvarchar AmenityName UK
        varchar IconName
    }
    CourtAmenities {
        int CourtID PK,FK
        int AmenityID PK,FK
    }
    TimeSlots {
        int SlotID PK
        time StartTime
        time EndTime
        int SlotDurationMinutes "Computed PERSISTED"
        varchar TimeBand
    }
    Holidays {
        int HolidayID PK
        date HolidayDate UK
        nvarchar HolidayName
    }
    PricingRules {
        int PricingRuleID PK
        int BranchID FK
        varchar CourtType
        varchar DayCategory
        varchar TimeBand
        decimal PricePerSlot
        bit IsActive
        datetime2 SysStartTime "Temporal HIDDEN"
        datetime2 SysEndTime "Temporal HIDDEN"
    }
    PricingRulesHistory {
        int PricingRuleID
        int BranchID
        varchar CourtType
        varchar DayCategory
        varchar TimeBand
        decimal PricePerSlot
        bit IsActive
        datetime2 SysStartTime
        datetime2 SysEndTime
    }
    StaffUsers {
        int StaffID PK
        int BranchID FK "NULL = Global Admin"
        varchar Username UK
        varchar PasswordHash
        nvarchar FullName
        varchar Role
        bit IsActive
        datetime2 CreatedAt
    }
    CourtMaintenance {
        int MaintenanceID PK
        int CourtID FK
        date MaintenanceDate
        int StartSlotID FK
        int EndSlotID FK
        nvarchar Reason
        varchar Status
        int CreatedByStaffID FK
        datetime2 CreatedAt
    }
    SystemSettings {
        varchar SettingKey PK
        nvarchar SettingValue
        nvarchar Description
        datetime2 UpdatedAt
        int UpdatedByStaffID FK "NULL"
    }

    Branches ||--o{ BranchOperatingHours : "has"
    Branches ||--o{ Courts : "contains"
    Branches ||--o{ PricingRules : "defines"
    Branches ||--o{ StaffUsers : "employs"
    Courts ||--o{ CourtAmenities : "maps"
    Amenities ||--o{ CourtAmenities : "maps"
    Courts ||--o{ CourtMaintenance : "scheduled"
    TimeSlots ||--o{ CourtMaintenance : "start_slot"
    TimeSlots ||--o{ CourtMaintenance : "end_slot"
    StaffUsers ||--o{ CourtMaintenance : "created_by"
    StaffUsers ||--o{ SystemSettings : "updated_by"
    PricingRules ||..o{ PricingRulesHistory : "SYSTEM_VERSIONING"
```

### 2.3 Schema `customer` (5 bảng — PII boundary)

```mermaid
erDiagram
    MembershipTiers {
        int TierID PK
        varchar TierName UK
        decimal MinTotalSpent
        decimal DiscountPercent
        bit AllowPayLater
        int MaxUnpaidBookings
    }
    Customers {
        int CustomerID PK
        nvarchar FullName
        varchar Phone UK
        varchar Email UK "Filtered UNIQUE WHERE NOT NULL"
        varchar PasswordHash
        int TierID FK
        decimal TotalSpent
        int LoyaltyPoints
        decimal WalletBalance
        bit IsActive
        bit IsDeleted
        datetime2 CreatedAt
        datetime2 DeletedAt
    }
    WalletTransactions {
        int WalletTxID PK
        int CustomerID FK
        varchar TransactionType
        decimal Amount
        decimal BalanceBefore
        decimal BalanceAfter
        varchar ReferenceCode
        nvarchar Note
        int CreatedByStaffID FK "NULL"
        datetime2 CreatedAt
    }
    Notifications {
        int NotificationID PK
        int CustomerID FK "ON DELETE CASCADE"
        nvarchar Title
        nvarchar Message
        varchar NotificationType
        int RelatedBookingID
        bit IsRead
        datetime2 CreatedAt
    }
    Reviews {
        int ReviewID PK
        int BookingID UK,FK
        int CustomerID FK
        int BranchID FK
        int CourtID FK
        tinyint Rating
        nvarchar Comment
        datetime2 CreatedAt
    }

    MembershipTiers ||--o{ Customers : "classifies"
    Customers ||--o{ WalletTransactions : "owns"
    Customers ||--o{ Notifications : "receives"
    Customers ||--o{ Reviews : "writes"
```

### 2.4 Schema `booking` (7 bảng), `pos` (3 bảng) & `audit` (1 bảng)

```mermaid
erDiagram
    Vouchers {
        int VoucherID PK
        varchar VoucherCode UK
        nvarchar Description
        varchar DiscountType
        decimal DiscountValue
        decimal MaxDiscountAmount
        decimal MinOrderAmount
        datetime2 ValidFrom
        datetime2 ValidTo
        int MaxUsage
        int UsedCount
        int UsagePerUser
        bit IsActive
    }
    RecurringPlans {
        int RecurringPlanID PK
        varchar PlanCode UK
        int BranchID FK
        int CustomerID FK "NULL"
        nvarchar GuestName
        varchar GuestPhone
        int CourtID FK
        varchar DaysOfWeekCsv
        date StartDate
        date EndDate
        int StartSlotID FK
        int EndSlotID FK
        decimal DiscountPercent
        varchar Status
        datetime2 CreatedAt
    }
    Bookings {
        int BookingID PK
        varchar BookingCode UK
        int BranchID FK
        int CustomerID FK "NULL"
        nvarchar GuestName "DENY SELECT sys_admin"
        varchar GuestPhone "DENY SELECT sys_admin"
        int RecurringPlanID FK "NULL"
        varchar BookingChannel
        varchar PaymentTerm
        varchar Status
        datetime2 HoldExpiresAt
        decimal TotalCourtAmount
        bit NeedsReassignment
        nvarchar Note
        int CreatedByStaffID FK "NULL"
        datetime2 CreatedAt
        datetime2 UpdatedAt
    }
    BookingSlots {
        int BookingSlotID PK
        int BookingID FK
        int CourtID FK
        date PlayDate
        int SlotID FK
        decimal UnitPrice
        varchar SlotStatus
        datetime2 CreatedAt
    }
    VoucherUsages {
        int VoucherUsageID PK
        int VoucherID FK
        int CustomerID FK "NULL"
        varchar GuestPhone
        int BookingID UK,FK
        decimal DiscountApplied
        datetime2 UsedAt
    }
    Invoices {
        int InvoiceID PK
        varchar InvoiceCode UK
        int BookingID UK,FK
        int BranchID FK
        date InvoiceDate
        decimal CourtSubtotal
        decimal PosSubtotal
        decimal RentalSubtotal
        decimal MemberDiscount
        decimal VoucherDiscount
        decimal RecurringDiscount
        decimal TotalDiscount "Computed PERSISTED"
        decimal FinalAmount "Computed PERSISTED"
        decimal PaidAmount
        varchar PaymentStatus
        datetime2 CreatedAt
        datetime2 UpdatedAt
    }
    Payments {
        int PaymentID PK
        int InvoiceID FK
        varchar TransactionType
        varchar PaymentMethod
        decimal Amount
        varchar Status
        varchar TransactionRef
        int ProcessedByStaffID FK "NULL"
        datetime2 PaidAt
    }
    Products {
        int ProductID PK
        int BranchID FK
        varchar SKU
        nvarchar ProductName
        varchar Category
        varchar ItemKind
        decimal UnitPrice
        int StockQuantity
        int ReorderLevel
        bit IsActive
        bit IsDeleted
    }
    InvoiceProductItems {
        int InvoiceItemID PK
        int InvoiceID FK
        int ProductID FK
        int Quantity
        decimal UnitPrice
        decimal LineTotal "Computed PERSISTED"
        int AddedByStaffID FK "NULL"
        datetime2 AddedAt
    }
    EquipmentRentals {
        int RentalID PK
        int InvoiceID FK
        int ProductID FK
        int Quantity
        decimal RentalUnitFee
        decimal DamageFee
        decimal TotalRentalFee "Computed PERSISTED"
        varchar RentalStatus
        datetime2 RentedAt
        datetime2 ReturnedAt
    }
    AuditLogs {
        bigint AuditLogID PK
        varchar TableName
        varchar RecordID
        varchar ActionType
        nvarchar OldValues
        nvarchar NewValues
        nvarchar ChangedByActor
        datetime2 ChangedAt
    }

    RecurringPlans ||--o{ Bookings : "generates"
    Bookings ||--|{ BookingSlots : "locks"
    Bookings ||--|| Invoices : "billed_by"
    Bookings ||--o| VoucherUsages : "applies"
    Vouchers ||--o{ VoucherUsages : "tracked_in"
    Invoices ||--o{ Payments : "settled_by"
    Invoices ||--o{ InvoiceProductItems : "includes"
    Invoices ||--o{ EquipmentRentals : "rents"
    Products ||--o{ InvoiceProductItems : "sold_in"
    Products ||--o{ EquipmentRentals : "rented_as"
```

---

## 3. Lược đồ Quan hệ & Từ điển Ràng buộc (27 Bảng)

> **Quy ước `ON DELETE`:** Chỉ dùng `ON DELETE CASCADE` ở quan hệ phụ thuộc hoàn toàn (`org.CourtAmenities`, `customer.Notifications`). Toàn bộ các bảng giao dịch & danh mục lõi đều dùng `ON DELETE NO ACTION` để bảo toàn sổ sách kế toán.

### 3.1 Schema `org` (11 bảng + 1 Temporal History)

| # | Bảng | PK | FK (`ON DELETE`) | `UNIQUE` | `CHECK` chính | Ghi chú đặc biệt |
|---:|---|---|---|---|---|---|
| 1 | `org.Branches` | `BranchID INT IDENTITY` | — | `UQ_Branches_Code (BranchCode)` | `CK_Branches_City`, `CK_Branches_Lat` (`-90..90`), `CK_Branches_Lng` (`-180..180`), `CK_Branches_PhoneFormat` *(ALTER)* | Soft delete (`IsDeleted`, `DeletedAt`) |
| 2 | `org.BranchOperatingHours` | `OperatingHourID INT IDENTITY` | `BranchID -> org.Branches` (`NO ACTION`) | `UQ_BranchOperatingHours_BranchDay (BranchID, DayType)` | `DayType IN ('Weekday','Weekend')`, `CloseTime > OpenTime` | Giờ mở/đóng theo ngày thường/cuối tuần |
| 3 | `org.Courts` | `CourtID INT IDENTITY` | `BranchID -> org.Branches` (`NO ACTION`) | `UQ_Courts_BranchCode (BranchID, CourtCode)` | `CourtType IN ('Standard','VIP','Competition')`, `SurfaceType IN ('PVC','Wood','Cement')`, `Status IN ('Active','Maintenance','Inactive')` | Trigger `INSTEAD OF DELETE` chặn xóa cứng |
| 4 | `org.Amenities` | `AmenityID INT IDENTITY` | — | `UQ_Amenities_Name (AmenityName)` | — | Danh mục tiện ích sân |
| 5 | `org.CourtAmenities` | `(CourtID, AmenityID)` | `CourtID -> org.Courts` (**`CASCADE`**), `AmenityID -> org.Amenities` (**`CASCADE`**) | PK tổ hợp | — | Bảng tách quan hệ **M:N** |
| 6 | `org.TimeSlots` | `SlotID INT IDENTITY` | — | `UQ_TimeSlots_Range (StartTime, EndTime)` | `TimeBand IN ('OffPeak','Normal','Peak','LateNight')`, `EndTime > StartTime` | **Computed Column:** `SlotDurationMinutes PERSISTED` |
| 7 | `org.Holidays` | `HolidayID INT IDENTITY` | — | `UQ_Holidays_Date (HolidayDate)` | — | Phục vụ hàm `org.fn_GetDayCategory` |
| 8 | `org.PricingRules` | `PricingRuleID INT IDENTITY` | `BranchID -> org.Branches` (`NO ACTION`) | `UQ_PricingRules_Key (BranchID, CourtType, DayCategory, TimeBand)` | `CourtType`, `DayCategory`, `TimeBand`, `PricePerSlot >= 0` | **Temporal Table** (`HISTORY_TABLE = org.PricingRulesHistory`) + Trigger audit |
| 9 | `org.StaffUsers` | `StaffID INT IDENTITY` | `BranchID -> org.Branches` (`NO ACTION`, NULL=Admin) | `UQ_StaffUsers_Username (Username)` | `Role IN ('Staff','Manager','Admin')` | Lưu `PasswordHash` (`bcrypt`) |
| 10 | `org.CourtMaintenance` | `MaintenanceID INT IDENTITY` | `CourtID -> org.Courts`, `StartSlotID/EndSlotID -> org.TimeSlots`, `CreatedByStaffID -> org.StaffUsers` (`NO ACTION`) | — | `Status IN ('PendingConflict','Active','Completed','Cancelled')`, `EndSlotID >= StartSlotID` | Index `IX_CourtMaintenance_CourtDateStatus` |
| 11 | `org.SystemSettings` | `SettingKey VARCHAR(50)` | `UpdatedByStaffID -> org.StaffUsers` (`NO ACTION`, NULL) | — | — | Khóa tự nhiên (Natural PK) |

### 3.2 Schema `customer` (5 bảng)

| # | Bảng | PK | FK (`ON DELETE`) | `UNIQUE` | `CHECK` chính | Ghi chú đặc biệt |
|---:|---|---|---|---|---|---|
| 12 | `customer.MembershipTiers` | `TierID INT IDENTITY` | — | `UQ_MembershipTiers_Name (TierName)` | `TierName IN ('Bronze','Silver','Gold','Platinum')`, `MinTotalSpent >= 0`, `DiscountPercent BETWEEN 0 AND 100`, `MaxUnpaidBookings >= 0` | Bậc thang ưu đãi & quyền `PayLater` |
| 13 | `customer.Customers` | `CustomerID INT IDENTITY` | `TierID -> customer.MembershipTiers` (`NO ACTION`) | `UQ_Customers_Phone (Phone)`, **`UX_Customers_Email_NotNull`** *(Filtered Unique `WHERE Email IS NOT NULL`)* | `TotalSpent >= 0`, `LoyaltyPoints >= 0`, `WalletBalance >= 0`, `CK_Customers_PhoneFormat` *(ALTER)* | PII — bị `DENY` với `role_sys_admin` |
| 14 | `customer.WalletTransactions` | `WalletTxID INT IDENTITY` | `CustomerID -> customer.Customers`, `CreatedByStaffID -> org.StaffUsers` (`NO ACTION`) | — | `TransactionType IN ('TopUp','BookingPayment','PosPayment','Refund')`, `Amount > 0`, `BalanceBefore >= 0`, `BalanceAfter >= 0` | Sổ cái ví nội bộ |
| 15 | `customer.Notifications` | `NotificationID INT IDENTITY` | `CustomerID -> customer.Customers` (**`CASCADE`**) | — | `NotificationType IN ('BookingConfirmed','HoldExpiring','MaintenanceConflict','RefundProcessed','TierUpgraded','General')` | Thông báo phụ thuộc vòng đời khách hàng |
| 16 | `customer.Reviews` | `ReviewID INT IDENTITY` | `BookingID -> booking.Bookings`, `CustomerID -> customer.Customers`, `BranchID -> org.Branches`, `CourtID -> org.Courts` (`NO ACTION`) | `UQ_Reviews_Booking (BookingID)` | `CK_Reviews_Rating` (`Rating BETWEEN 1 AND 5`) | Quan hệ 1:0..1 với `booking.Bookings` |

### 3.3 Schema `booking` (7 bảng)

| # | Bảng | PK | FK (`ON DELETE`) | `UNIQUE` | `CHECK` chính | Ghi chú đặc biệt |
|---:|---|---|---|---|---|---|
| 17 | `booking.Vouchers` | `VoucherID INT IDENTITY` | — | `UQ_Vouchers_Code (VoucherCode)` | `DiscountType IN ('Percent','Fixed')`, `DiscountValue > 0`, `MaxDiscountAmount >= 0`, `MinOrderAmount >= 0`, `MaxUsage > 0`, `UsedCount >= 0`, `UsagePerUser > 0`, `ValidTo > ValidFrom`, `UsedCount <= MaxUsage` | Chống vượt quota ở tầng DB |
| 18 | `booking.RecurringPlans` | `RecurringPlanID INT IDENTITY` | `BranchID -> org.Branches`, `CustomerID -> customer.Customers` (NULL), `CourtID -> org.Courts`, `StartSlotID/EndSlotID -> org.TimeSlots` (`NO ACTION`) | `UQ_RecurringPlans_Code (PlanCode)` | `DiscountPercent BETWEEN 0 AND 50`, `Status IN ('Active','Completed','Cancelled')`, `EndDate >= StartDate`, `EndSlotID >= StartSlotID` | Ngoại lệ nhẹ 1NF có chủ đích: `DaysOfWeekCsv` |
| 19 | `booking.Bookings` | `BookingID INT IDENTITY` | `BranchID -> org.Branches`, `CustomerID -> customer.Customers` (NULL), `RecurringPlanID -> booking.RecurringPlans` (NULL), `CreatedByStaffID -> org.StaffUsers` (NULL) (`NO ACTION`) | `UQ_Bookings_Code (BookingCode)` | `BookingChannel IN ('Online','WalkIn','Recurring')`, `PaymentTerm IN ('Prepaid','PayLater')`, `Status IN ('PendingPayment','Confirmed','CheckedIn','Completed','Cancelled','Expired')`, `TotalCourtAmount >= 0`, `CK_Bookings_GuestPhoneFormat` *(ALTER)* | PII columns `GuestName`, `GuestPhone` bị `DENY SELECT` với `role_sys_admin` |
| 20 | `booking.BookingSlots` | `BookingSlotID INT IDENTITY` | `BookingID -> booking.Bookings`, `CourtID -> org.Courts`, `SlotID -> org.TimeSlots` (`NO ACTION`) | **`UX_BookingSlots_NoDoubleBook`** *(Filtered Unique `WHERE SlotStatus IN ('Held','Booked')`)* | `UnitPrice >= 0`, `SlotStatus IN ('Held','Booked','Released')` | Price Snapshot + chặn double-booking vật lý |
| 21 | `booking.VoucherUsages` | `VoucherUsageID INT IDENTITY` | `VoucherID -> booking.Vouchers`, `CustomerID -> customer.Customers` (NULL), `BookingID -> booking.Bookings` (`NO ACTION`) | `UQ_VoucherUsages_Booking (BookingID)` | `DiscountApplied >= 0` | Tách lịch sử áp voucher (1 đơn tối đa 1 voucher) |
| 22 | `booking.Invoices` | `InvoiceID INT IDENTITY` | `BookingID -> booking.Bookings`, `BranchID -> org.Branches` (`NO ACTION`) | `UQ_Invoices_Code (InvoiceCode)`, `UQ_Invoices_Booking (BookingID)` | Các cột tiền `>= 0`, `PaymentStatus IN ('Unpaid','PartiallyPaid','Paid','Refunded')` | **2 Computed Columns (`PERSISTED`):** `TotalDiscount`, `FinalAmount` |
| 23 | `booking.Payments` | `PaymentID INT IDENTITY` | `InvoiceID -> booking.Invoices`, `ProcessedByStaffID -> org.StaffUsers` (NULL) (`NO ACTION`) | — | `TransactionType IN ('Payment','Refund')`, `PaymentMethod IN ('Cash','BankTransfer','Wallet')`, `Amount > 0`, `Status IN ('Completed','PendingBankTransfer','Failed')` | Trigger tự cập nhật `PaidAmount`, điểm & hạng |

### 3.4 Schema `pos` (3 bảng) & `audit` (1 bảng)

| # | Bảng | PK | FK (`ON DELETE`) | `UNIQUE` | `CHECK` chính | Ghi chú đặc biệt |
|---:|---|---|---|---|---|---|
| 24 | `pos.Products` | `ProductID INT IDENTITY` | `BranchID -> org.Branches` (`NO ACTION`) | `UQ_Products_BranchSKU (BranchID, SKU)` | `Category IN ('Beverage','Shuttlecock','Accessory','RentalGear')`, `ItemKind IN ('Consumable','Rental')`, `UnitPrice >= 0`, `StockQuantity >= 0`, `ReorderLevel >= 0` | Soft delete (`IsDeleted`) |
| 25 | `pos.InvoiceProductItems` | `InvoiceItemID INT IDENTITY` | `InvoiceID -> booking.Invoices`, `ProductID -> pos.Products`, `AddedByStaffID -> org.StaffUsers` (NULL) (`NO ACTION`) | — | `Quantity > 0`, `UnitPrice >= 0` | M:N + **Computed Column:** `LineTotal PERSISTED` + Trigger trừ kho |
| 26 | `pos.EquipmentRentals` | `RentalID INT IDENTITY` | `InvoiceID -> booking.Invoices`, `ProductID -> pos.Products` (`NO ACTION`) | — | `Quantity > 0`, `RentalUnitFee >= 0`, `DamageFee >= 0`, `RentalStatus IN ('Rented','Returned','Damaged')` | **Computed Column:** `TotalRentalFee PERSISTED` + Trigger tồn kho |
| 27 | `audit.AuditLogs` | `AuditLogID BIGINT IDENTITY` | — | — | `ActionType IN ('INSERT','UPDATE','DELETE','PRICE_CHANGE','CANCEL','REFUND','REASSIGN','SECURITY')` | Tuyệt đối không lưu PII khách hàng |

---

## 4. Computed Columns, Temporal Table, Views, Indexes & Triggers

### 4.1 Computed Columns (`PERSISTED` — 5 cột)

| Bảng | Cột | Biểu thức tính toán |
|---|---|---|
| `org.TimeSlots` | `SlotDurationMinutes` | `DATEDIFF(MINUTE, StartTime, EndTime) PERSISTED` |
| `booking.Invoices` | `TotalDiscount` | `(MemberDiscount + VoucherDiscount + RecurringDiscount) PERSISTED` |
| `booking.Invoices` | `FinalAmount` | `CASE WHEN (CourtSubtotal + PosSubtotal + RentalSubtotal - MemberDiscount - VoucherDiscount - RecurringDiscount) < 0 THEN CAST(0 AS DECIMAL(14,0)) ELSE (CourtSubtotal + PosSubtotal + RentalSubtotal - MemberDiscount - VoucherDiscount - RecurringDiscount) END PERSISTED` |
| `pos.InvoiceProductItems` | `LineTotal` | `(CAST(Quantity AS DECIMAL(14,0)) * UnitPrice) PERSISTED` |
| `pos.EquipmentRentals` | `TotalRentalFee` | `(CAST(Quantity AS DECIMAL(14,0)) * RentalUnitFee + DamageFee) PERSISTED` |

### 4.2 Temporal Table (`SYSTEM_VERSIONING = ON`)

- **`org.PricingRules`** ↔ **`org.PricingRulesHistory`**
  - Period columns: `SysStartTime DATETIME2(7) GENERATED ALWAYS AS ROW START HIDDEN`, `SysEndTime DATETIME2(7) GENERATED ALWAYS AS ROW END HIDDEN`
  - Truy vấn lịch sử giá tại thời điểm bất kỳ bằng `SELECT ... FROM org.PricingRules FOR SYSTEM_TIME AS OF @as_of`.

### 4.3 Views & Indexed View (10 Views trong Schema `analytics`)

| # | Tên View | Nguồn file | Loại | Kỹ thuật / Mục đích |
|---:|---|---|---|---|
| 1 | `analytics.vw_BranchDailyRevenue_Indexed` | `04_views.sql` | **Indexed View** (`WITH SCHEMABINDING`) | `COUNT_BIG(*)` + `UNIQUE CLUSTERED INDEX CIX_vw_BranchDailyRevenue (BranchID, InvoiceDate)`; truy vấn bằng `WITH (NOEXPAND)` |
| 2 | `analytics.vw_UnifiedCashflow` | `04_views.sql` | Standard View | `UNION ALL` hợp nhất dòng tiền `Court` / `POS` / `Rental` |
| 3 | `analytics.vw_DailyCourtSchedule` | `04_views.sql` | Standard View | Render nhanh lưới lịch đặt sân trong ngày |
| 4 | `analytics.vw_PeakHourStats` | `04_views.sql` | Standard View | Mật độ & doanh thu theo `TimeBand` / `SlotID` |
| 5 | `analytics.vw_BranchRatings` | `04_views.sql` | Standard View | Điểm trung bình sao & lượt đánh giá trên bản đồ Leaflet |
| 6 | `analytics.vw_BranchCourtCatalog` | `04b_views_reporting_c.sql` | Reporting View (C) | Danh mục sân active kèm `STRING_AGG` tiện ích |
| 7 | `analytics.vw_CustomerBookingHistory` | `04b_views_reporting_c.sql` | Reporting View (C) | Lịch sử đặt sân khách hàng (kèm `BranchID` để lọc chi nhánh; PII — chặn `Admin`) |
| 8 | `analytics.vw_LowStockAlert` | `04b_views_reporting_c.sql` | Reporting View (C) | Cảnh báo tồn kho POS `StockQuantity <= ReorderLevel` (kèm `BranchID`) |
| 9 | `analytics.vw_TopSellingProducts` | `04b_views_reporting_c.sql` | Reporting View (C) | Thống kê sản phẩm POS bán chạy (`GROUP BY` + `HAVING`, `ISNULL`/`COALESCE`, chỉ tính hóa đơn `Paid` & đơn chưa hủy/hết hạn) |
| 10 | `analytics.vw_VoucherEffectiveness` | `04b_views_reporting_c.sql` | Reporting View (C) | Hiệu quả voucher (`LEFT JOIN` hiện cả mã 0 lượt dùng, `NULLIF` chống chia cho 0; doanh thu/giảm giá tính trên hóa đơn `Paid`, giữ `RecordedUsedCount` để đối chiếu) |

### 4.4 Non-Clustered, Filtered & Covering Indexes (`db/02_constraints_and_indexes.sql` + `db/04_views.sql`)

| Tên Index | Bảng / View | Loại | Khóa & `INCLUDE` / `WHERE` |
|---|---|---|---|
| `UX_Customers_Email_NotNull` | `customer.Customers` | Filtered Unique | `(Email)` `WHERE Email IS NOT NULL` |
| `UX_BookingSlots_NoDoubleBook` | `booking.BookingSlots` | Filtered Unique | `(CourtID, PlayDate, SlotID)` `WHERE SlotStatus IN ('Held', 'Booked')` |
| `IX_BookingSlots_DateStatus_Cover` | `booking.BookingSlots` | Covering | `(PlayDate, SlotStatus, CourtID)` `INCLUDE (SlotID, BookingID, UnitPrice)` |
| `IX_Bookings_BranchStatusDate` | `booking.Bookings` | Composite Covering | `(BranchID, Status, CreatedAt DESC)` `INCLUDE (BookingCode, CustomerID, GuestPhone, TotalCourtAmount, PaymentTerm, NeedsReassignment)` |
| `IX_Bookings_GuestPhone` | `booking.Bookings` | Covering | `(GuestPhone, CreatedAt DESC)` `INCLUDE (BookingCode, BranchID, Status, TotalCourtAmount, NeedsReassignment)` |
| `IX_Bookings_PendingHold` | `booking.Bookings` | Filtered | `(HoldExpiresAt)` `WHERE Status = 'PendingPayment'` |
| `IX_Invoices_BranchDate_Cover` | `booking.Invoices` | Covering | `(BranchID, PaymentStatus, InvoiceDate)` `INCLUDE (CourtSubtotal, PosSubtotal, RentalSubtotal, FinalAmount, PaidAmount)` |
| `IX_Payments_InvoicePaidAt` | `booking.Payments` | Covering | `(InvoiceID, TransactionType, Status)` `INCLUDE (Amount, PaymentMethod, PaidAt)` |
| `IX_Customers_TierSpent` | `customer.Customers` | Covering | `(TierID, TotalSpent DESC)` `INCLUDE (FullName, LoyaltyPoints, WalletBalance)` |
| `IX_CourtMaintenance_CourtDateStatus` | `org.CourtMaintenance` | Covering | `(CourtID, MaintenanceDate, Status)` `INCLUDE (StartSlotID, EndSlotID)` |
| `CIX_vw_BranchDailyRevenue` | `analytics.vw_BranchDailyRevenue_Indexed` | Unique Clustered (Indexed View) | `(BranchID, InvoiceDate)` |

### 4.5 Multi-Row Triggers (`db/06_triggers.sql`)

| # | Tên Trigger | Bảng | Sự kiện | Hành vi chính |
|---:|---|---|---|---|
| 1 | `pos.trg_InvoiceProductItems_AfterChange` | `pos.InvoiceProductItems` | `AFTER INSERT, UPDATE, DELETE` | Tính chênh lệch kho set-based; chặn bán âm kho (`THROW 50010`); cập nhật `StockQuantity` và đồng bộ `Invoices.PosSubtotal` |
| 2 | `pos.trg_EquipmentRentals_AfterChange` | `pos.EquipmentRentals` | `AFTER INSERT, UPDATE, DELETE` | Trừ/hoàn kho dụng cụ thuê (`Rented`); chặn âm kho (`THROW 50010`); đồng bộ `Invoices.RentalSubtotal` |
| 3 | `booking.trg_BookingSlots_SyncCourtAmount` | `booking.BookingSlots` | `AFTER INSERT, UPDATE, DELETE` | Đồng bộ `Bookings.TotalCourtAmount` và `Invoices.CourtSubtotal` theo tổng `UnitPrice` các slot `Held`/`Booked` |
| 4 | `booking.trg_Payments_UpdateLoyaltyAndTier` | `booking.Payments` | `AFTER INSERT` | Cộng `PaidAmount`, cập nhật `PaymentStatus`, cộng `TotalSpent` & `LoyaltyPoints` (1 điểm/10.000đ), tự xét nâng hạng `MembershipTiers` & tạo `Notification` |
| 5 | `org.trg_PricingRules_Audit` | `org.PricingRules` | `AFTER UPDATE` | Ghi lịch sử thay đổi giá vào `audit.AuditLogs` (`PRICE_CHANGE`, JSON `OldValues`/`NewValues`, phi-PII) |
| 6 | `org.trg_Courts_PreventHardDelete` | `org.Courts` | `INSTEAD OF DELETE` | Chặn xóa cứng sân đã từng phát sinh `BookingSlots` (`THROW 50011`), yêu cầu Soft Delete |
