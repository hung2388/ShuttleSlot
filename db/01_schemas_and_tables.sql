-- ============================================================================
-- ShuttleSlot DB - 01_schemas_and_tables.sql
-- 6 Schemas + 27 Normalized Tables (3NF/BCNF) + 1 Temporal History Table
-- ============================================================================
USE [ShuttleSlotDB];
GO

SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
GO

-- 1. Create 6 Domain Schemas
CREATE SCHEMA [org];
GO
CREATE SCHEMA [customer];
GO
CREATE SCHEMA [booking];
GO
CREATE SCHEMA [pos];
GO
CREATE SCHEMA [analytics];
GO
CREATE SCHEMA [audit];
GO

-- ============================================================================
-- SCHEMA: org (11 Tables + 1 Temporal History)
-- ============================================================================

CREATE TABLE org.Branches (
    BranchID   INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_Branches PRIMARY KEY,
    BranchCode VARCHAR(20)       NOT NULL CONSTRAINT UQ_Branches_Code UNIQUE,
    BranchName NVARCHAR(150)     NOT NULL,
    City       NVARCHAR(50)      NOT NULL CONSTRAINT CK_Branches_City CHECK (City IN (N'Hà Nội', N'TP. Hồ Chí Minh')),
    Address    NVARCHAR(255)     NOT NULL,
    Phone      VARCHAR(20)       NOT NULL,
    Latitude   DECIMAL(9,6)      NOT NULL CONSTRAINT CK_Branches_Lat CHECK (Latitude BETWEEN -90 AND 90),
    Longitude  DECIMAL(9,6)      NOT NULL CONSTRAINT CK_Branches_Lng CHECK (Longitude BETWEEN -180 AND 180),
    IsActive   BIT               NOT NULL CONSTRAINT DF_Branches_IsActive DEFAULT (1),
    IsDeleted  BIT               NOT NULL CONSTRAINT DF_Branches_IsDeleted DEFAULT (0),
    CreatedAt  DATETIME2(0)      NOT NULL CONSTRAINT DF_Branches_CreatedAt DEFAULT (SYSDATETIME()),
    DeletedAt  DATETIME2(0)      NULL
);
GO

CREATE TABLE org.BranchOperatingHours (
    OperatingHourID INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_BranchOperatingHours PRIMARY KEY,
    BranchID        INT               NOT NULL CONSTRAINT FK_BranchOperatingHours_Branch REFERENCES org.Branches(BranchID) ON DELETE NO ACTION,
    DayType         VARCHAR(10)       NOT NULL CONSTRAINT CK_BranchOperatingHours_DayType CHECK (DayType IN ('Weekday', 'Weekend')),
    OpenTime        TIME(0)           NOT NULL,
    CloseTime       TIME(0)           NOT NULL,
    CONSTRAINT CK_BranchOperatingHours_Range CHECK (CloseTime > OpenTime),
    CONSTRAINT UQ_BranchOperatingHours_BranchDay UNIQUE (BranchID, DayType)
);
GO

CREATE TABLE org.Courts (
    CourtID     INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_Courts PRIMARY KEY,
    BranchID    INT               NOT NULL CONSTRAINT FK_Courts_Branch REFERENCES org.Branches(BranchID) ON DELETE NO ACTION,
    CourtCode   VARCHAR(20)       NOT NULL,
    CourtName   NVARCHAR(100)     NOT NULL,
    CourtType   VARCHAR(20)       NOT NULL CONSTRAINT CK_Courts_CourtType CHECK (CourtType IN ('Standard', 'VIP', 'Competition')),
    SurfaceType VARCHAR(20)       NOT NULL CONSTRAINT CK_Courts_SurfaceType CHECK (SurfaceType IN ('PVC', 'Wood', 'Cement')),
    Zone        NVARCHAR(50)      NOT NULL CONSTRAINT DF_Courts_Zone DEFAULT (N'Khu A'),
    IsIndoor    BIT               NOT NULL CONSTRAINT DF_Courts_IsIndoor DEFAULT (1),
    HasAC       BIT               NOT NULL CONSTRAINT DF_Courts_HasAC DEFAULT (0),
    Status      VARCHAR(20)       NOT NULL CONSTRAINT DF_Courts_Status DEFAULT ('Active')
                                           CONSTRAINT CK_Courts_Status CHECK (Status IN ('Active', 'Maintenance', 'Inactive')),
    IsDeleted   BIT               NOT NULL CONSTRAINT DF_Courts_IsDeleted DEFAULT (0),
    CreatedAt   DATETIME2(0)      NOT NULL CONSTRAINT DF_Courts_CreatedAt DEFAULT (SYSDATETIME()),
    DeletedAt   DATETIME2(0)      NULL,
    CONSTRAINT UQ_Courts_BranchCode UNIQUE (BranchID, CourtCode)
);
GO

CREATE TABLE org.Amenities (
    AmenityID   INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_Amenities PRIMARY KEY,
    AmenityName NVARCHAR(100)     NOT NULL CONSTRAINT UQ_Amenities_Name UNIQUE,
    IconName    VARCHAR(50)       NULL
);
GO

-- M:N Decomposition + ON DELETE CASCADE
CREATE TABLE org.CourtAmenities (
    CourtID   INT NOT NULL CONSTRAINT FK_CourtAmenities_Court REFERENCES org.Courts(CourtID) ON DELETE CASCADE,
    AmenityID INT NOT NULL CONSTRAINT FK_CourtAmenities_Amenity REFERENCES org.Amenities(AmenityID) ON DELETE CASCADE,
    CONSTRAINT PK_CourtAmenities PRIMARY KEY (CourtID, AmenityID)
);
GO

-- 36 Fixed 30-Minute Slots + PERSISTED Computed Column
CREATE TABLE org.TimeSlots (
    SlotID              INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_TimeSlots PRIMARY KEY,
    StartTime           TIME(0)           NOT NULL,
    EndTime             TIME(0)           NOT NULL,
    SlotDurationMinutes AS DATEDIFF(MINUTE, StartTime, EndTime) PERSISTED,
    TimeBand            VARCHAR(20)       NOT NULL CONSTRAINT CK_TimeSlots_TimeBand CHECK (TimeBand IN ('OffPeak', 'Normal', 'Peak', 'LateNight')),
    CONSTRAINT CK_TimeSlots_Range CHECK (EndTime > StartTime),
    CONSTRAINT UQ_TimeSlots_Range UNIQUE (StartTime, EndTime)
);
GO

CREATE TABLE org.Holidays (
    HolidayID   INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_Holidays PRIMARY KEY,
    HolidayDate DATE              NOT NULL CONSTRAINT UQ_Holidays_Date UNIQUE,
    HolidayName NVARCHAR(150)     NOT NULL
);
GO

-- SQL Server 2022/2025 Temporal Table (SYSTEM_VERSIONING = ON)
CREATE TABLE org.PricingRules (
    PricingRuleID INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_PricingRules PRIMARY KEY,
    BranchID      INT               NOT NULL CONSTRAINT FK_PricingRules_Branch REFERENCES org.Branches(BranchID) ON DELETE NO ACTION,
    CourtType     VARCHAR(20)       NOT NULL CONSTRAINT CK_PricingRules_CourtType CHECK (CourtType IN ('Standard', 'VIP', 'Competition')),
    DayCategory   VARCHAR(15)       NOT NULL CONSTRAINT CK_PricingRules_DayCategory CHECK (DayCategory IN ('Weekday', 'Weekend', 'Holiday')),
    TimeBand      VARCHAR(20)       NOT NULL CONSTRAINT CK_PricingRules_TimeBand CHECK (TimeBand IN ('OffPeak', 'Normal', 'Peak', 'LateNight')),
    PricePerSlot  DECIMAL(12,0)     NOT NULL CONSTRAINT CK_PricingRules_Price CHECK (PricePerSlot >= 0),
    IsActive      BIT               NOT NULL CONSTRAINT DF_PricingRules_IsActive DEFAULT (1),
    SysStartTime  DATETIME2(7) GENERATED ALWAYS AS ROW START HIDDEN NOT NULL,
    SysEndTime    DATETIME2(7) GENERATED ALWAYS AS ROW END   HIDDEN NOT NULL,
    PERIOD FOR SYSTEM_TIME (SysStartTime, SysEndTime),
    CONSTRAINT UQ_PricingRules_Key UNIQUE (BranchID, CourtType, DayCategory, TimeBand)
)
WITH (SYSTEM_VERSIONING = ON (HISTORY_TABLE = org.PricingRulesHistory));
GO

CREATE TABLE org.StaffUsers (
    StaffID      INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_StaffUsers PRIMARY KEY,
    BranchID     INT               NULL     CONSTRAINT FK_StaffUsers_Branch REFERENCES org.Branches(BranchID) ON DELETE NO ACTION,
    Username     VARCHAR(50)       NOT NULL CONSTRAINT UQ_StaffUsers_Username UNIQUE,
    PasswordHash VARCHAR(255)      NOT NULL,
    FullName     NVARCHAR(100)     NOT NULL,
    Role         VARCHAR(20)       NOT NULL CONSTRAINT CK_StaffUsers_Role CHECK (Role IN ('Staff', 'Manager', 'Admin')),
    IsActive     BIT               NOT NULL CONSTRAINT DF_StaffUsers_IsActive DEFAULT (1),
    CreatedAt    DATETIME2(0)      NOT NULL CONSTRAINT DF_StaffUsers_CreatedAt DEFAULT (SYSDATETIME())
);
GO

CREATE TABLE org.CourtMaintenance (
    MaintenanceID    INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_CourtMaintenance PRIMARY KEY,
    CourtID          INT               NOT NULL CONSTRAINT FK_CourtMaintenance_Court REFERENCES org.Courts(CourtID) ON DELETE NO ACTION,
    MaintenanceDate  DATE              NOT NULL,
    StartSlotID      INT               NOT NULL CONSTRAINT FK_CourtMaintenance_StartSlot REFERENCES org.TimeSlots(SlotID) ON DELETE NO ACTION,
    EndSlotID        INT               NOT NULL CONSTRAINT FK_CourtMaintenance_EndSlot REFERENCES org.TimeSlots(SlotID) ON DELETE NO ACTION,
    Reason           NVARCHAR(255)     NOT NULL,
    Status           VARCHAR(20)       NOT NULL CONSTRAINT DF_CourtMaintenance_Status DEFAULT ('PendingConflict')
                                                CONSTRAINT CK_CourtMaintenance_Status CHECK (Status IN ('PendingConflict', 'Active', 'Completed', 'Cancelled')),
    CreatedByStaffID INT               NOT NULL CONSTRAINT FK_CourtMaintenance_Staff REFERENCES org.StaffUsers(StaffID) ON DELETE NO ACTION,
    CreatedAt        DATETIME2(0)      NOT NULL CONSTRAINT DF_CourtMaintenance_CreatedAt DEFAULT (SYSDATETIME()),
    CONSTRAINT CK_CourtMaintenance_SlotRange CHECK (EndSlotID >= StartSlotID)
);
GO

CREATE TABLE org.SystemSettings (
    SettingKey       VARCHAR(50)   NOT NULL CONSTRAINT PK_SystemSettings PRIMARY KEY,
    SettingValue     NVARCHAR(200) NOT NULL,
    Description      NVARCHAR(255) NULL,
    UpdatedAt        DATETIME2(0)  NOT NULL CONSTRAINT DF_SystemSettings_UpdatedAt DEFAULT (SYSDATETIME()),
    UpdatedByStaffID INT           NULL     CONSTRAINT FK_SystemSettings_Staff REFERENCES org.StaffUsers(StaffID) ON DELETE NO ACTION
);
GO

-- ============================================================================
-- SCHEMA: customer (4 Tables created here; Reviews created after booking.Bookings)
-- ============================================================================

CREATE TABLE customer.MembershipTiers (
    TierID            INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_MembershipTiers PRIMARY KEY,
    TierName          VARCHAR(20)       NOT NULL CONSTRAINT UQ_MembershipTiers_Name UNIQUE
                                                 CONSTRAINT CK_MembershipTiers_Name CHECK (TierName IN ('Bronze', 'Silver', 'Gold', 'Platinum')),
    MinTotalSpent     DECIMAL(14,0)     NOT NULL CONSTRAINT CK_MembershipTiers_MinSpent CHECK (MinTotalSpent >= 0),
    DiscountPercent   DECIMAL(5,2)      NOT NULL CONSTRAINT CK_MembershipTiers_Discount CHECK (DiscountPercent BETWEEN 0 AND 100),
    AllowPayLater     BIT               NOT NULL CONSTRAINT DF_MembershipTiers_PayLater DEFAULT (0),
    MaxUnpaidBookings INT               NOT NULL CONSTRAINT DF_MembershipTiers_MaxUnpaid DEFAULT (0)
                                                 CONSTRAINT CK_MembershipTiers_MaxUnpaid CHECK (MaxUnpaidBookings >= 0)
);
GO

CREATE TABLE customer.Customers (
    CustomerID    INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_Customers PRIMARY KEY,
    FullName      NVARCHAR(100)     NOT NULL,
    Phone         VARCHAR(15)       NOT NULL CONSTRAINT UQ_Customers_Phone UNIQUE,
    Email         VARCHAR(150)      NULL,
    PasswordHash  VARCHAR(255)      NOT NULL,
    TierID        INT               NOT NULL CONSTRAINT DF_Customers_Tier DEFAULT (1)
                                             CONSTRAINT FK_Customers_Tier REFERENCES customer.MembershipTiers(TierID) ON DELETE NO ACTION,
    TotalSpent    DECIMAL(14,0)     NOT NULL CONSTRAINT DF_Customers_TotalSpent DEFAULT (0)
                                             CONSTRAINT CK_Customers_TotalSpent CHECK (TotalSpent >= 0),
    LoyaltyPoints INT               NOT NULL CONSTRAINT DF_Customers_Points DEFAULT (0)
                                             CONSTRAINT CK_Customers_Points CHECK (LoyaltyPoints >= 0),
    WalletBalance DECIMAL(14,0)     NOT NULL CONSTRAINT DF_Customers_Wallet DEFAULT (0)
                                             CONSTRAINT CK_Customers_Wallet CHECK (WalletBalance >= 0),
    IsActive      BIT               NOT NULL CONSTRAINT DF_Customers_IsActive DEFAULT (1),
    IsDeleted     BIT               NOT NULL CONSTRAINT DF_Customers_IsDeleted DEFAULT (0),
    CreatedAt     DATETIME2(0)      NOT NULL CONSTRAINT DF_Customers_CreatedAt DEFAULT (SYSDATETIME()),
    DeletedAt     DATETIME2(0)      NULL
);
GO

CREATE TABLE customer.WalletTransactions (
    WalletTxID       INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_WalletTransactions PRIMARY KEY,
    CustomerID       INT               NOT NULL CONSTRAINT FK_WalletTransactions_Customer REFERENCES customer.Customers(CustomerID) ON DELETE NO ACTION,
    TransactionType  VARCHAR(20)       NOT NULL CONSTRAINT CK_WalletTransactions_Type CHECK (TransactionType IN ('TopUp', 'BookingPayment', 'PosPayment', 'Refund')),
    Amount           DECIMAL(14,0)     NOT NULL CONSTRAINT CK_WalletTransactions_Amount CHECK (Amount > 0),
    BalanceBefore    DECIMAL(14,0)     NOT NULL CONSTRAINT CK_WalletTransactions_BalBefore CHECK (BalanceBefore >= 0),
    BalanceAfter     DECIMAL(14,0)     NOT NULL CONSTRAINT CK_WalletTransactions_BalAfter CHECK (BalanceAfter >= 0),
    ReferenceCode    VARCHAR(30)       NULL,
    Note             NVARCHAR(255)     NULL,
    CreatedByStaffID INT               NULL     CONSTRAINT FK_WalletTransactions_Staff REFERENCES org.StaffUsers(StaffID) ON DELETE NO ACTION,
    CreatedAt        DATETIME2(0)      NOT NULL CONSTRAINT DF_WalletTransactions_CreatedAt DEFAULT (SYSDATETIME())
);
GO

-- ON DELETE CASCADE for dependent user notifications
CREATE TABLE customer.Notifications (
    NotificationID   INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_Notifications PRIMARY KEY,
    CustomerID       INT               NOT NULL CONSTRAINT FK_Notifications_Customer REFERENCES customer.Customers(CustomerID) ON DELETE CASCADE,
    Title            NVARCHAR(150)     NOT NULL,
    Message          NVARCHAR(500)     NOT NULL,
    NotificationType VARCHAR(30)       NOT NULL CONSTRAINT CK_Notifications_Type CHECK (NotificationType IN ('BookingConfirmed', 'HoldExpiring', 'MaintenanceConflict', 'RefundProcessed', 'TierUpgraded', 'General')),
    RelatedBookingID INT               NULL,
    IsRead           BIT               NOT NULL CONSTRAINT DF_Notifications_IsRead DEFAULT (0),
    CreatedAt        DATETIME2(0)      NOT NULL CONSTRAINT DF_Notifications_CreatedAt DEFAULT (SYSDATETIME())
);
GO

-- ============================================================================
-- SCHEMA: booking (7 Tables)
-- ============================================================================

CREATE TABLE booking.Vouchers (
    VoucherID         INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_Vouchers PRIMARY KEY,
    VoucherCode       VARCHAR(30)       NOT NULL CONSTRAINT UQ_Vouchers_Code UNIQUE,
    Description       NVARCHAR(255)     NULL,
    DiscountType      VARCHAR(15)       NOT NULL CONSTRAINT CK_Vouchers_Type CHECK (DiscountType IN ('Percent', 'Fixed')),
    DiscountValue     DECIMAL(12,0)     NOT NULL CONSTRAINT CK_Vouchers_Value CHECK (DiscountValue > 0),
    MaxDiscountAmount DECIMAL(12,0)     NULL     CONSTRAINT CK_Vouchers_MaxDiscount CHECK (MaxDiscountAmount >= 0),
    MinOrderAmount    DECIMAL(12,0)     NOT NULL CONSTRAINT DF_Vouchers_MinOrder DEFAULT (0)
                                                 CONSTRAINT CK_Vouchers_MinOrder CHECK (MinOrderAmount >= 0),
    ValidFrom         DATETIME2(0)      NOT NULL,
    ValidTo           DATETIME2(0)      NOT NULL,
    MaxUsage          INT               NOT NULL CONSTRAINT CK_Vouchers_MaxUsage CHECK (MaxUsage > 0),
    UsedCount         INT               NOT NULL CONSTRAINT DF_Vouchers_UsedCount DEFAULT (0)
                                                 CONSTRAINT CK_Vouchers_UsedCount CHECK (UsedCount >= 0),
    UsagePerUser      INT               NOT NULL CONSTRAINT DF_Vouchers_UsagePerUser DEFAULT (1)
                                                 CONSTRAINT CK_Vouchers_UsagePerUser CHECK (UsagePerUser > 0),
    IsActive          BIT               NOT NULL CONSTRAINT DF_Vouchers_IsActive DEFAULT (1),
    CONSTRAINT CK_Vouchers_DateRange CHECK (ValidTo > ValidFrom),
    CONSTRAINT CK_Vouchers_UsageLimit CHECK (UsedCount <= MaxUsage)
);
GO

CREATE TABLE booking.RecurringPlans (
    RecurringPlanID INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_RecurringPlans PRIMARY KEY,
    PlanCode        VARCHAR(25)       NOT NULL CONSTRAINT UQ_RecurringPlans_Code UNIQUE,
    BranchID        INT               NOT NULL CONSTRAINT FK_RecurringPlans_Branch REFERENCES org.Branches(BranchID) ON DELETE NO ACTION,
    CustomerID      INT               NULL     CONSTRAINT FK_RecurringPlans_Customer REFERENCES customer.Customers(CustomerID) ON DELETE NO ACTION,
    GuestName       NVARCHAR(100)     NULL,
    GuestPhone      VARCHAR(15)       NOT NULL,
    CourtID         INT               NOT NULL CONSTRAINT FK_RecurringPlans_Court REFERENCES org.Courts(CourtID) ON DELETE NO ACTION,
    DaysOfWeekCsv   VARCHAR(20)       NOT NULL,
    StartDate       DATE              NOT NULL,
    EndDate         DATE              NOT NULL,
    StartSlotID     INT               NOT NULL CONSTRAINT FK_RecurringPlans_StartSlot REFERENCES org.TimeSlots(SlotID) ON DELETE NO ACTION,
    EndSlotID       INT               NOT NULL CONSTRAINT FK_RecurringPlans_EndSlot REFERENCES org.TimeSlots(SlotID) ON DELETE NO ACTION,
    DiscountPercent DECIMAL(5,2)      NOT NULL CONSTRAINT DF_RecurringPlans_Discount DEFAULT (5.00)
                                               CONSTRAINT CK_RecurringPlans_Discount CHECK (DiscountPercent BETWEEN 0 AND 50),
    Status          VARCHAR(20)       NOT NULL CONSTRAINT DF_RecurringPlans_Status DEFAULT ('Active')
                                               CONSTRAINT CK_RecurringPlans_Status CHECK (Status IN ('Active', 'Completed', 'Cancelled')),
    CreatedAt       DATETIME2(0)      NOT NULL CONSTRAINT DF_RecurringPlans_CreatedAt DEFAULT (SYSDATETIME()),
    CONSTRAINT CK_RecurringPlans_DateRange CHECK (EndDate >= StartDate),
    CONSTRAINT CK_RecurringPlans_SlotRange CHECK (EndSlotID >= StartSlotID)
);
GO

CREATE TABLE booking.Bookings (
    BookingID         INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_Bookings PRIMARY KEY,
    BookingCode       VARCHAR(25)       NOT NULL CONSTRAINT UQ_Bookings_Code UNIQUE,
    BranchID          INT               NOT NULL CONSTRAINT FK_Bookings_Branch REFERENCES org.Branches(BranchID) ON DELETE NO ACTION,
    CustomerID        INT               NULL     CONSTRAINT FK_Bookings_Customer REFERENCES customer.Customers(CustomerID) ON DELETE NO ACTION,
    GuestName         NVARCHAR(100)     NULL,
    GuestPhone        VARCHAR(15)       NOT NULL,
    RecurringPlanID   INT               NULL     CONSTRAINT FK_Bookings_RecurringPlan REFERENCES booking.RecurringPlans(RecurringPlanID) ON DELETE NO ACTION,
    BookingChannel    VARCHAR(15)       NOT NULL CONSTRAINT CK_Bookings_Channel CHECK (BookingChannel IN ('Online', 'WalkIn', 'Recurring')),
    PaymentTerm       VARCHAR(15)       NOT NULL CONSTRAINT DF_Bookings_PaymentTerm DEFAULT ('Prepaid')
                                                 CONSTRAINT CK_Bookings_PaymentTerm CHECK (PaymentTerm IN ('Prepaid', 'PayLater')),
    Status            VARCHAR(20)       NOT NULL CONSTRAINT DF_Bookings_Status DEFAULT ('PendingPayment')
                                                 CONSTRAINT CK_Bookings_Status CHECK (Status IN ('PendingPayment', 'Confirmed', 'CheckedIn', 'Completed', 'Cancelled', 'Expired')),
    HoldExpiresAt     DATETIME2(0)      NULL,
    TotalCourtAmount  DECIMAL(14,0)     NOT NULL CONSTRAINT DF_Bookings_TotalCourt DEFAULT (0)
                                                 CONSTRAINT CK_Bookings_TotalCourt CHECK (TotalCourtAmount >= 0),
    NeedsReassignment BIT               NOT NULL CONSTRAINT DF_Bookings_NeedsReassign DEFAULT (0),
    Note              NVARCHAR(500)     NULL,
    CreatedByStaffID  INT               NULL     CONSTRAINT FK_Bookings_Staff REFERENCES org.StaffUsers(StaffID) ON DELETE NO ACTION,
    CreatedAt         DATETIME2(0)      NOT NULL CONSTRAINT DF_Bookings_CreatedAt DEFAULT (SYSDATETIME()),
    UpdatedAt         DATETIME2(0)      NOT NULL CONSTRAINT DF_Bookings_UpdatedAt DEFAULT (SYSDATETIME())
);
GO

CREATE TABLE booking.BookingSlots (
    BookingSlotID INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_BookingSlots PRIMARY KEY,
    BookingID     INT               NOT NULL CONSTRAINT FK_BookingSlots_Booking REFERENCES booking.Bookings(BookingID) ON DELETE NO ACTION,
    CourtID       INT               NOT NULL CONSTRAINT FK_BookingSlots_Court REFERENCES org.Courts(CourtID) ON DELETE NO ACTION,
    PlayDate      DATE              NOT NULL,
    SlotID        INT               NOT NULL CONSTRAINT FK_BookingSlots_Slot REFERENCES org.TimeSlots(SlotID) ON DELETE NO ACTION,
    UnitPrice     DECIMAL(12,0)     NOT NULL CONSTRAINT CK_BookingSlots_Price CHECK (UnitPrice >= 0),
    SlotStatus    VARCHAR(15)       NOT NULL CONSTRAINT DF_BookingSlots_Status DEFAULT ('Held')
                                             CONSTRAINT CK_BookingSlots_Status CHECK (SlotStatus IN ('Held', 'Booked', 'Released')),
    CreatedAt     DATETIME2(0)      NOT NULL CONSTRAINT DF_BookingSlots_CreatedAt DEFAULT (SYSDATETIME())
);
GO

CREATE TABLE booking.VoucherUsages (
    VoucherUsageID  INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_VoucherUsages PRIMARY KEY,
    VoucherID       INT               NOT NULL CONSTRAINT FK_VoucherUsages_Voucher REFERENCES booking.Vouchers(VoucherID) ON DELETE NO ACTION,
    CustomerID      INT               NULL     CONSTRAINT FK_VoucherUsages_Customer REFERENCES customer.Customers(CustomerID) ON DELETE NO ACTION,
    GuestPhone      VARCHAR(15)       NOT NULL,
    BookingID       INT               NOT NULL CONSTRAINT UQ_VoucherUsages_Booking UNIQUE
                                               CONSTRAINT FK_VoucherUsages_Booking REFERENCES booking.Bookings(BookingID) ON DELETE NO ACTION,
    DiscountApplied DECIMAL(12,0)     NOT NULL CONSTRAINT CK_VoucherUsages_Discount CHECK (DiscountApplied >= 0),
    UsedAt          DATETIME2(0)      NOT NULL CONSTRAINT DF_VoucherUsages_UsedAt DEFAULT (SYSDATETIME())
);
GO

CREATE TABLE booking.Invoices (
    InvoiceID         INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_Invoices PRIMARY KEY,
    InvoiceCode       VARCHAR(25)       NOT NULL CONSTRAINT UQ_Invoices_Code UNIQUE,
    BookingID         INT               NOT NULL CONSTRAINT UQ_Invoices_Booking UNIQUE
                                                 CONSTRAINT FK_Invoices_Booking REFERENCES booking.Bookings(BookingID) ON DELETE NO ACTION,
    BranchID          INT               NOT NULL CONSTRAINT FK_Invoices_Branch REFERENCES org.Branches(BranchID) ON DELETE NO ACTION,
    InvoiceDate       DATE              NOT NULL CONSTRAINT DF_Invoices_Date DEFAULT (CAST(SYSDATETIME() AS DATE)),
    CourtSubtotal     DECIMAL(14,0)     NOT NULL CONSTRAINT DF_Invoices_CourtSub DEFAULT (0) CONSTRAINT CK_Invoices_CourtSub CHECK (CourtSubtotal >= 0),
    PosSubtotal       DECIMAL(14,0)     NOT NULL CONSTRAINT DF_Invoices_PosSub DEFAULT (0) CONSTRAINT CK_Invoices_PosSub CHECK (PosSubtotal >= 0),
    RentalSubtotal    DECIMAL(14,0)     NOT NULL CONSTRAINT DF_Invoices_RentalSub DEFAULT (0) CONSTRAINT CK_Invoices_RentalSub CHECK (RentalSubtotal >= 0),
    MemberDiscount    DECIMAL(14,0)     NOT NULL CONSTRAINT DF_Invoices_MemDisc DEFAULT (0) CONSTRAINT CK_Invoices_MemDisc CHECK (MemberDiscount >= 0),
    VoucherDiscount   DECIMAL(14,0)     NOT NULL CONSTRAINT DF_Invoices_VouDisc DEFAULT (0) CONSTRAINT CK_Invoices_VouDisc CHECK (VoucherDiscount >= 0),
    RecurringDiscount DECIMAL(14,0)     NOT NULL CONSTRAINT DF_Invoices_RecDisc DEFAULT (0) CONSTRAINT CK_Invoices_RecDisc CHECK (RecurringDiscount >= 0),
    TotalDiscount     AS (MemberDiscount + VoucherDiscount + RecurringDiscount) PERSISTED,
    FinalAmount       AS (
        CASE
            WHEN (CourtSubtotal + PosSubtotal + RentalSubtotal - MemberDiscount - VoucherDiscount - RecurringDiscount) < 0
                THEN CAST(0 AS DECIMAL(14,0))
            ELSE (CourtSubtotal + PosSubtotal + RentalSubtotal - MemberDiscount - VoucherDiscount - RecurringDiscount)
        END
    ) PERSISTED,
    PaidAmount        DECIMAL(14,0)     NOT NULL CONSTRAINT DF_Invoices_PaidAmount DEFAULT (0) CONSTRAINT CK_Invoices_PaidAmount CHECK (PaidAmount >= 0),
    PaymentStatus     VARCHAR(20)       NOT NULL CONSTRAINT DF_Invoices_PayStatus DEFAULT ('Unpaid')
                                                 CONSTRAINT CK_Invoices_PayStatus CHECK (PaymentStatus IN ('Unpaid', 'PartiallyPaid', 'Paid', 'Refunded')),
    CreatedAt         DATETIME2(0)      NOT NULL CONSTRAINT DF_Invoices_CreatedAt DEFAULT (SYSDATETIME()),
    UpdatedAt         DATETIME2(0)      NOT NULL CONSTRAINT DF_Invoices_UpdatedAt DEFAULT (SYSDATETIME())
);
GO

CREATE TABLE booking.Payments (
    PaymentID          INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_Payments PRIMARY KEY,
    InvoiceID          INT               NOT NULL CONSTRAINT FK_Payments_Invoice REFERENCES booking.Invoices(InvoiceID) ON DELETE NO ACTION,
    TransactionType    VARCHAR(15)       NOT NULL CONSTRAINT CK_Payments_TxType CHECK (TransactionType IN ('Payment', 'Refund')),
    PaymentMethod      VARCHAR(20)       NOT NULL CONSTRAINT CK_Payments_Method CHECK (PaymentMethod IN ('Cash', 'BankTransfer', 'Wallet')),
    Amount             DECIMAL(14,0)     NOT NULL CONSTRAINT CK_Payments_Amount CHECK (Amount > 0),
    Status             VARCHAR(25)       NOT NULL CONSTRAINT DF_Payments_Status DEFAULT ('Completed')
                                                  CONSTRAINT CK_Payments_Status CHECK (Status IN ('Completed', 'PendingBankTransfer', 'Failed')),
    TransactionRef     VARCHAR(60)       NULL,
    ProcessedByStaffID INT               NULL     CONSTRAINT FK_Payments_Staff REFERENCES org.StaffUsers(StaffID) ON DELETE NO ACTION,
    PaidAt             DATETIME2(0)      NOT NULL CONSTRAINT DF_Payments_PaidAt DEFAULT (SYSDATETIME())
);
GO

-- 5th Table in schema customer (after booking.Bookings exists)
CREATE TABLE customer.Reviews (
    ReviewID   INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_Reviews PRIMARY KEY,
    BookingID  INT               NOT NULL CONSTRAINT UQ_Reviews_Booking UNIQUE
                                          CONSTRAINT FK_Reviews_Booking REFERENCES booking.Bookings(BookingID) ON DELETE NO ACTION,
    CustomerID INT               NOT NULL CONSTRAINT FK_Reviews_Customer REFERENCES customer.Customers(CustomerID) ON DELETE NO ACTION,
    BranchID   INT               NOT NULL CONSTRAINT FK_Reviews_Branch REFERENCES org.Branches(BranchID) ON DELETE NO ACTION,
    CourtID    INT               NOT NULL CONSTRAINT FK_Reviews_Court REFERENCES org.Courts(CourtID) ON DELETE NO ACTION,
    Rating     TINYINT           NOT NULL CONSTRAINT CK_Reviews_Rating CHECK (Rating BETWEEN 1 AND 5),
    Comment    NVARCHAR(1000)    NULL,
    CreatedAt  DATETIME2(0)      NOT NULL CONSTRAINT DF_Reviews_CreatedAt DEFAULT (SYSDATETIME())
);
GO

-- ============================================================================
-- SCHEMA: pos (3 Tables)
-- ============================================================================

CREATE TABLE pos.Products (
    ProductID     INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_Products PRIMARY KEY,
    BranchID      INT               NOT NULL CONSTRAINT FK_Products_Branch REFERENCES org.Branches(BranchID) ON DELETE NO ACTION,
    SKU           VARCHAR(30)       NOT NULL,
    ProductName   NVARCHAR(120)     NOT NULL,
    Category      VARCHAR(20)       NOT NULL CONSTRAINT CK_Products_Category CHECK (Category IN ('Beverage', 'Shuttlecock', 'Accessory', 'RentalGear')),
    ItemKind      VARCHAR(15)       NOT NULL CONSTRAINT CK_Products_ItemKind CHECK (ItemKind IN ('Consumable', 'Rental')),
    UnitPrice     DECIMAL(12,0)     NOT NULL CONSTRAINT CK_Products_Price CHECK (UnitPrice >= 0),
    StockQuantity INT               NOT NULL CONSTRAINT DF_Products_Stock DEFAULT (0)
                                             CONSTRAINT CK_Products_Stock CHECK (StockQuantity >= 0),
    ReorderLevel  INT               NOT NULL CONSTRAINT DF_Products_Reorder DEFAULT (10)
                                             CONSTRAINT CK_Products_Reorder CHECK (ReorderLevel >= 0),
    IsActive      BIT               NOT NULL CONSTRAINT DF_Products_IsActive DEFAULT (1),
    IsDeleted     BIT               NOT NULL CONSTRAINT DF_Products_IsDeleted DEFAULT (0),
    CONSTRAINT UQ_Products_BranchSKU UNIQUE (BranchID, SKU)
);
GO

-- M:N + PERSISTED Computed Column
CREATE TABLE pos.InvoiceProductItems (
    InvoiceItemID  INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_InvoiceProductItems PRIMARY KEY,
    InvoiceID      INT               NOT NULL CONSTRAINT FK_InvoiceProductItems_Invoice REFERENCES booking.Invoices(InvoiceID) ON DELETE NO ACTION,
    ProductID      INT               NOT NULL CONSTRAINT FK_InvoiceProductItems_Product REFERENCES pos.Products(ProductID) ON DELETE NO ACTION,
    Quantity       INT               NOT NULL CONSTRAINT CK_InvoiceProductItems_Qty CHECK (Quantity > 0),
    UnitPrice      DECIMAL(12,0)     NOT NULL CONSTRAINT CK_InvoiceProductItems_Price CHECK (UnitPrice >= 0),
    LineTotal      AS (CAST(Quantity AS DECIMAL(14,0)) * UnitPrice) PERSISTED,
    AddedByStaffID INT               NULL     CONSTRAINT FK_InvoiceProductItems_Staff REFERENCES org.StaffUsers(StaffID) ON DELETE NO ACTION,
    AddedAt        DATETIME2(0)      NOT NULL CONSTRAINT DF_InvoiceProductItems_AddedAt DEFAULT (SYSDATETIME())
);
GO

CREATE TABLE pos.EquipmentRentals (
    RentalID       INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_EquipmentRentals PRIMARY KEY,
    InvoiceID      INT               NOT NULL CONSTRAINT FK_EquipmentRentals_Invoice REFERENCES booking.Invoices(InvoiceID) ON DELETE NO ACTION,
    ProductID      INT               NOT NULL CONSTRAINT FK_EquipmentRentals_Product REFERENCES pos.Products(ProductID) ON DELETE NO ACTION,
    Quantity       INT               NOT NULL CONSTRAINT CK_EquipmentRentals_Qty CHECK (Quantity > 0),
    RentalUnitFee  DECIMAL(12,0)     NOT NULL CONSTRAINT CK_EquipmentRentals_Fee CHECK (RentalUnitFee >= 0),
    DamageFee      DECIMAL(12,0)     NOT NULL CONSTRAINT DF_EquipmentRentals_DamageFee DEFAULT (0)
                                              CONSTRAINT CK_EquipmentRentals_DamageFee CHECK (DamageFee >= 0),
    TotalRentalFee AS (CAST(Quantity AS DECIMAL(14,0)) * RentalUnitFee + DamageFee) PERSISTED,
    RentalStatus   VARCHAR(15)       NOT NULL CONSTRAINT DF_EquipmentRentals_Status DEFAULT ('Rented')
                                              CONSTRAINT CK_EquipmentRentals_Status CHECK (RentalStatus IN ('Rented', 'Returned', 'Damaged')),
    RentedAt       DATETIME2(0)      NOT NULL CONSTRAINT DF_EquipmentRentals_RentedAt DEFAULT (SYSDATETIME()),
    ReturnedAt     DATETIME2(0)      NULL
);
GO

-- ============================================================================
-- SCHEMA: audit (1 Table - Strictly PII-Free)
-- ============================================================================

CREATE TABLE audit.AuditLogs (
    AuditLogID     BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT PK_AuditLogs PRIMARY KEY,
    TableName      VARCHAR(100)         NOT NULL,
    RecordID       VARCHAR(50)          NOT NULL,
    ActionType     VARCHAR(20)          NOT NULL CONSTRAINT CK_AuditLogs_Action CHECK (ActionType IN ('INSERT', 'UPDATE', 'DELETE', 'PRICE_CHANGE', 'CANCEL', 'REFUND', 'REASSIGN', 'SECURITY')),
    OldValues      NVARCHAR(MAX)        NULL,
    NewValues      NVARCHAR(MAX)        NULL,
    ChangedByActor NVARCHAR(100)        NOT NULL,
    ChangedAt      DATETIME2(0)         NOT NULL CONSTRAINT DF_AuditLogs_ChangedAt DEFAULT (SYSDATETIME())
);
GO
