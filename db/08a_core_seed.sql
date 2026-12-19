-- ============================================================================
-- ShuttleSlot DB - 08a_core_seed.sql (Owned by Lead - 100% Standalone Core Seed)
-- Demo Password for ALL seeded accounts: Password123!
-- ============================================================================
USE [ShuttleSlotDB];
GO

SET NOCOUNT ON;
SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
GO

DECLARE @PwdHash VARCHAR(255) = '$2b$12$5.DLsHxyq/2B1CdvMtnZ0umfxHmGmLID.mHvc92cFnr0UXLhErI6.';

-- 1. Branches (2 Ha Noi + 1 TP. Ho Chi Minh)
INSERT INTO org.Branches (BranchCode, BranchName, City, Address, Phone, Latitude, Longitude)
VALUES
    ('HN-HBT', N'ShuttleSlot Bách Khoa (Hai Bà Trưng)', N'Hà Nội',         N'Số 1 Đại Cồ Việt, Hai Bà Trưng, Hà Nội', '02438681111', 21.005500, 105.843100),
    ('HN-CG',  N'ShuttleSlot Cầu Giấy',                  N'Hà Nội',         N'Số 144 Xuân Thủy, Cầu Giấy, Hà Nội',     '02437542222', 21.036200, 105.790600),
    ('HCM-Q7', N'ShuttleSlot Phú Mỹ Hưng (Quận 7)',      N'TP. Hồ Chí Minh',N'Số 801 Nguyễn Văn Linh, Quận 7, TP.HCM', '02854123333', 10.729500, 106.721800);

-- 2. Branch Operating Hours (Weekday 06:00-22:00, Weekend 05:00-23:00)
INSERT INTO org.BranchOperatingHours (BranchID, DayType, OpenTime, CloseTime)
SELECT BranchID, 'Weekday', '06:00:00', '22:00:00' FROM org.Branches
UNION ALL
SELECT BranchID, 'Weekend', '05:00:00', '23:00:00' FROM org.Branches;

-- 3. Courts (20 courts total: 8 HN-HBT, 6 HN-CG, 6 HCM-Q7)
INSERT INTO org.Courts (BranchID, CourtCode, CourtName, CourtType, SurfaceType, Zone, IsIndoor, HasAC, Status)
VALUES
    -- HN-HBT (BranchID = 1)
    (1, 'S01', N'Sân 1 - Tiêu chuẩn', 'Standard',    'PVC',    N'Khu A', 1, 0, 'Active'),
    (1, 'S02', N'Sân 2 - Tiêu chuẩn', 'Standard',    'PVC',    N'Khu A', 1, 0, 'Active'),
    (1, 'S03', N'Sân 3 - Tiêu chuẩn', 'Standard',    'PVC',    N'Khu A', 1, 0, 'Active'),
    (1, 'S04', N'Sân 4 - Tiêu chuẩn', 'Standard',    'Wood',   N'Khu B', 1, 0, 'Active'),
    (1, 'S05', N'Sân 5 - Tiêu chuẩn', 'Standard',    'Cement', N'Khu B', 1, 0, 'Active'),
    (1, 'V01', N'Sân VIP 1 (Điều hòa)','VIP',        'PVC',    N'Khu VIP', 1, 1, 'Active'),
    (1, 'V02', N'Sân VIP 2 (Điều hòa)','VIP',        'PVC',    N'Khu VIP', 1, 1, 'Active'),
    (1, 'C01', N'Sân Thi Đấu 1',      'Competition', 'PVC',    N'Khu Trung Tâm', 1, 1, 'Active'),
    -- HN-CG (BranchID = 2)
    (2, 'S01', N'Sân 1 - Cầu Giấy',   'Standard',    'PVC',    N'Khu A', 1, 0, 'Active'),
    (2, 'S02', N'Sân 2 - Cầu Giấy',   'Standard',    'PVC',    N'Khu A', 1, 0, 'Active'),
    (2, 'S03', N'Sân 3 - Cầu Giấy',   'Standard',    'Wood',   N'Khu A', 1, 0, 'Active'),
    (2, 'S04', N'Sân 4 - Cầu Giấy',   'Standard',    'PVC',    N'Khu B', 1, 0, 'Active'),
    (2, 'V01', N'Sân VIP 1 - Cầu Giấy','VIP',        'PVC',    N'Khu VIP', 1, 1, 'Active'),
    (2, 'V02', N'Sân VIP 2 - Cầu Giấy','VIP',        'PVC',    N'Khu VIP', 1, 1, 'Active'),
    -- HCM-Q7 (BranchID = 3)
    (3, 'S01', N'Sân 1 - PMH',        'Standard',    'PVC',    N'Khu A', 1, 0, 'Active'),
    (3, 'S02', N'Sân 2 - PMH',        'Standard',    'PVC',    N'Khu A', 1, 0, 'Active'),
    (3, 'S03', N'Sân 3 - PMH',        'Standard',    'Wood',   N'Khu A', 1, 0, 'Active'),
    (3, 'V01', N'Sân VIP 1 - PMH',    'VIP',         'PVC',    N'Khu VIP', 1, 1, 'Active'),
    (3, 'V02', N'Sân VIP 2 - PMH',    'VIP',         'PVC',    N'Khu VIP', 1, 1, 'Active'),
    (3, 'C01', N'Sân Thi Đấu PMH',    'Competition', 'PVC',    N'Khu Trung Tâm', 1, 1, 'Active');

-- 4. Amenities & M:N CourtAmenities
INSERT INTO org.Amenities (AmenityName, IconName)
VALUES
    (N'Thảm Yonex chuẩn BWF', 'bi-award'),
    (N'Đèn LED chống chói',   'bi-lightbulb'),
    (N'Điều hòa trung tâm',   'bi-snow'),
    (N'Ghế chờ & quạt mát',   'bi-wind'),
    (N'Wifi miễn phí',        'bi-wifi'),
    (N'Bãi đỗ xe rộng',       'bi-p-circle');

INSERT INTO org.CourtAmenities (CourtID, AmenityID)
SELECT c.CourtID, a.AmenityID
FROM org.Courts AS c
CROSS JOIN org.Amenities AS a
WHERE a.AmenityID IN (2, 4, 5, 6)
   OR (a.AmenityID = 1 AND c.SurfaceType = 'PVC')
   OR (a.AmenityID = 3 AND c.HasAC = 1);

-- 5. 36 Fixed 30-Minute TimeSlots (05:00 -> 23:00)
;WITH Nums AS (
    SELECT TOP (36) ROW_NUMBER() OVER (ORDER BY (SELECT NULL)) - 1 AS n
    FROM sys.all_objects
)
INSERT INTO org.TimeSlots (StartTime, EndTime, TimeBand)
SELECT
    DATEADD(MINUTE, n * 30, CAST('05:00:00' AS TIME(0))) AS StartTime,
    DATEADD(MINUTE, (n + 1) * 30, CAST('05:00:00' AS TIME(0))) AS EndTime,
    CASE
        WHEN n < 8  OR (n >= 14 AND n < 22) THEN 'OffPeak'   -- 05:00-09:00, 12:00-16:00
        WHEN (n >= 8 AND n < 14) OR (n >= 22 AND n < 24) THEN 'Normal' -- 09:00-12:00, 16:00-17:00
        WHEN n >= 24 AND n < 32 THEN 'Peak'                  -- 17:00-21:00
        ELSE 'LateNight'                                     -- 21:00-23:00
    END AS TimeBand
FROM Nums
ORDER BY n;

-- 6. Holidays
INSERT INTO org.Holidays (HolidayDate, HolidayName)
VALUES
    ('2026-01-01', N'Tết Dương Lịch 2026'),
    ('2026-04-30', N'Ngày Giải Phóng Miền Nam'),
    ('2026-05-01', N'Ngày Quốc Tế Lao Động'),
    ('2026-09-02', N'Ngày Quốc Khánh 2/9'),
    ('2026-12-25', N'Lễ Giáng Sinh'),
    ('2027-01-01', N'Tết Dương Lịch 2027');

-- 7. Dynamic Pricing Rules (3 Branches x 3 CourtTypes x 3 DayCategories x 4 TimeBands = 108 rows)
INSERT INTO org.PricingRules (BranchID, CourtType, DayCategory, TimeBand, PricePerSlot)
SELECT
    b.BranchID,
    ct.CourtType,
    dc.DayCategory,
    tb.TimeBand,
    CAST(
        (CASE ct.CourtType WHEN 'Standard' THEN 40000 WHEN 'VIP' THEN 65000 ELSE 90000 END)
      + (CASE b.BranchCode WHEN 'HCM-Q7' THEN 10000 WHEN 'HN-HBT' THEN 5000 ELSE 0 END)
      + (CASE dc.DayCategory WHEN 'Weekday' THEN 0 WHEN 'Weekend' THEN 10000 ELSE 20000 END)
      + (CASE tb.TimeBand WHEN 'OffPeak' THEN -5000 WHEN 'Normal' THEN 0 WHEN 'Peak' THEN 25000 ELSE 5000 END)
    AS DECIMAL(12,0))
FROM org.Branches AS b
CROSS JOIN (VALUES ('Standard'), ('VIP'), ('Competition')) AS ct(CourtType)
CROSS JOIN (VALUES ('Weekday'), ('Weekend'), ('Holiday')) AS dc(DayCategory)
CROSS JOIN (VALUES ('OffPeak'), ('Normal'), ('Peak'), ('LateNight')) AS tb(TimeBand);

-- 8. Staff, Manager, Admin Accounts (Password: Password123!)
INSERT INTO org.StaffUsers (BranchID, Username, PasswordHash, FullName, Role)
VALUES
    (NULL, 'admin',       @PwdHash, N'Nguyễn Quản Trị (System Admin)', 'Admin'),
    (1,    'manager_hn1', @PwdHash, N'Trần Quản Lý (HN Bách Khoa)',    'Manager'),
    (3,    'manager_hcm', @PwdHash, N'Lê Quản Lý (HCM Quận 7)',        'Manager'),
    (1,    'staff_hn1',   @PwdHash, N'Phạm Lễ Tân 1 (HN Bách Khoa)',   'Staff'),
    (2,    'staff_hn2',   @PwdHash, N'Hoàng Lễ Tân 2 (HN Cầu Giấy)',   'Staff'),
    (3,    'staff_hcm',   @PwdHash, N'Võ Lễ Tân 3 (HCM Quận 7)',       'Staff');

-- 9. System Settings
INSERT INTO org.SystemSettings (SettingKey, SettingValue, Description, UpdatedByStaffID)
VALUES
    ('HoldTimeoutMinutes',       '15',  N'Thời gian giữ chỗ đơn PendingPayment (phút)', 1),
    ('CancelFullRefundHours',    '24',  N'Số giờ hủy trước được hoàn 100%', 1),
    ('CancelHalfRefundHours',    '6',   N'Số giờ hủy trước được hoàn 50%', 1),
    ('RecurringDiscountPercent', '5',   N'Phần trăm giảm giá đặt lịch cố định định kỳ', 1),
    ('LoyaltyPointsPer10k',      '1',   N'Số điểm tích lũy cho mỗi 10.000đ thanh toán', 1);

-- 10. Membership Tiers (4 Tiers)
INSERT INTO customer.MembershipTiers (TierName, MinTotalSpent, DiscountPercent, AllowPayLater, MaxUnpaidBookings)
VALUES
    ('Bronze',   0,        0.00,  0, 0),
    ('Silver',   2000000,  5.00,  0, 0),
    ('Gold',     5000000,  10.00, 1, 2),
    ('Platinum', 10000000, 15.00, 1, 5);

-- 11. Sample Customers across all 4 Tiers (Password: Password123!)
INSERT INTO customer.Customers (FullName, Phone, Email, PasswordHash, TierID, TotalSpent, LoyaltyPoints, WalletBalance)
VALUES
    (N'Nguyễn Văn An (Bronze)',   '0901000001', 'an.bronze@shuttleslot.vn',   @PwdHash, 1, 500000,   50,   500000),
    (N'Trần Thị Bình (Silver)',   '0901000002', 'binh.silver@shuttleslot.vn', @PwdHash, 2, 2600000,  260,  1200000),
    (N'Lê Minh Cường (Gold)',     '0901000003', 'cuong.gold@shuttleslot.vn',  @PwdHash, 3, 6200000,  620,  2500000),
    (N'Phạm Thảo Vy (Platinum)',  '0901000004', 'vy.platinum@shuttleslot.vn', @PwdHash, 4, 12500000, 1250, 5000000),
    (N'Đặng Quốc Huy (Bronze)',   '0901000005', 'huy.demo@shuttleslot.vn',    @PwdHash, 1, 0,        0,    300000);

-- 12. POS Products (Consumables + RentalGear across 3 Branches)
INSERT INTO pos.Products (BranchID, SKU, ProductName, Category, ItemKind, UnitPrice, StockQuantity, ReorderLevel)
VALUES
    (1, 'BEV-AQUA',   N'Nước suối Aquafina 500ml',    'Beverage',    'Consumable', 10000,  80, 15),
    (1, 'BEV-REVIVE', N'Nước điện giải Revive',       'Beverage',    'Consumable', 15000,  60, 15),
    (1, 'SHT-YONEX',  N'Ống cầu Yonex AS-30 (12 quả)','Shuttlecock', 'Consumable', 260000, 25, 8),
    (1, 'RNT-RACKET', N'Thuê vợt Yonex Astrox (Buổi)','RentalGear',  'Rental',     50000,  12, 3),
    (1, 'RNT-SHOES',  N'Thuê giày cầu lông (Buổi)',   'RentalGear',  'Rental',     40000,  8,  2),
    (2, 'BEV-AQUA',   N'Nước suối Aquafina 500ml',    'Beverage',    'Consumable', 10000,  50, 15),
    (2, 'BEV-REVIVE', N'Nước điện giải Revive',       'Beverage',    'Consumable', 15000,  7,  15), -- Low stock demo!
    (2, 'SHT-VICTOR', N'Ống cầu Victor Master',       'Shuttlecock', 'Consumable', 240000, 20, 8),
    (2, 'RNT-RACKET', N'Thuê vợt Victor Thruster',    'RentalGear',  'Rental',     50000,  10, 3),
    (3, 'BEV-REVIVE', N'Nước điện giải Revive',       'Beverage',    'Consumable', 15000,  70, 15),
    (3, 'SHT-YONEX',  N'Ống cầu Yonex AS-30 (12 quả)','Shuttlecock', 'Consumable', 270000, 5,  8),  -- Low stock demo!
    (3, 'RNT-RACKET', N'Thuê vợt Lining Aeronaut',    'RentalGear',  'Rental',     55000,  10, 3);

-- 13. Vouchers
INSERT INTO booking.Vouchers (VoucherCode, Description, DiscountType, DiscountValue, MaxDiscountAmount, MinOrderAmount, ValidFrom, ValidTo, MaxUsage, UsagePerUser)
VALUES
    ('WELCOME20',  N'Giảm 20% tối đa 50.000đ cho đơn từ 100k', 'Percent', 20, 50000, 100000, '2026-01-01', '2027-12-31', 500, 2),
    ('SHUTTLE30K', N'Giảm thẳng 30.000đ cho đơn từ 150k',      'Fixed',   30000, NULL, 150000, '2026-01-01', '2027-12-31', 300, 2),
    ('VIP15',      N'Ưu đãi sân VIP giảm 15% tối đa 80k',      'Percent', 15, 80000, 200000, '2026-01-01', '2027-12-31', 200, 3),
    ('EXPIRED10',  N'Mã đã hết hạn (dùng test validation)',    'Percent', 10, 30000, 0,      '2025-01-01', '2025-12-31', 100, 1);

-- 14. Seed Realistic Historical Completed Bookings, Invoices, Payments, POS & Reviews
-- So Analytics Dashboard (Mean, Median, Mode, Var, Stdev, Indexed View) & Map Ratings work out of the box!
DECLARE @Today DATE = CAST(SYSDATETIME() AS DATE);

-- Insert 8 historical completed bookings across 3 branches over past 14 days
INSERT INTO booking.Bookings (BookingCode, BranchID, CustomerID, GuestName, GuestPhone, BookingChannel, PaymentTerm, Status, TotalCourtAmount, CreatedAt)
VALUES
    ('SS-20261205-00001', 1, 1, N'Nguyễn Văn An',  '0901000001', 'Online', 'Prepaid', 'Completed', 140000, DATEADD(DAY, -14, SYSDATETIME())),
    ('SS-20261207-00002', 1, 2, N'Trần Thị Bình',  '0901000002', 'Online', 'Prepaid', 'Completed', 280000, DATEADD(DAY, -12, SYSDATETIME())),
    ('SS-20261209-00003', 1, 3, N'Lê Minh Cường',  '0901000003', 'Online', 'Prepaid', 'Completed', 360000, DATEADD(DAY, -10, SYSDATETIME())),
    ('SS-20261211-00004', 2, 2, N'Trần Thị Bình',  '0901000002', 'Online', 'Prepaid', 'Completed', 190000, DATEADD(DAY, -8,  SYSDATETIME())),
    ('SS-20261213-00005', 2, 4, N'Phạm Thảo Vy',   '0901000004', 'Online', 'Prepaid', 'Completed', 260000, DATEADD(DAY, -6,  SYSDATETIME())),
    ('SS-20261215-00006', 3, 3, N'Lê Minh Cường',  '0901000003', 'Online', 'Prepaid', 'Completed', 320000, DATEADD(DAY, -4,  SYSDATETIME())),
    ('SS-20261216-00007', 3, 4, N'Phạm Thảo Vy',   '0901000004', 'Online', 'Prepaid', 'Completed', 420000, DATEADD(DAY, -3,  SYSDATETIME())),
    ('SS-20261217-00008', 1, NULL, N'Khách Vãng Lai A', '0988777666', 'WalkIn', 'Prepaid', 'Completed', 150000, DATEADD(DAY, -2, SYSDATETIME()));

-- Slots for those 8 historical bookings (Peak hours 18:00-19:30 -> Slots 27, 28, 29)
INSERT INTO booking.BookingSlots (BookingID, CourtID, PlayDate, SlotID, UnitPrice, SlotStatus)
VALUES
    (1, 1,  DATEADD(DAY, -14, @Today), 27, 70000, 'Booked'),
    (1, 1,  DATEADD(DAY, -14, @Today), 28, 70000, 'Booked'),
    (2, 6,  DATEADD(DAY, -12, @Today), 27, 95000, 'Booked'),
    (2, 6,  DATEADD(DAY, -12, @Today), 28, 95000, 'Booked'),
    (2, 6,  DATEADD(DAY, -12, @Today), 29, 90000, 'Booked'),
    (3, 8,  DATEADD(DAY, -10, @Today), 27, 120000, 'Booked'),
    (3, 8,  DATEADD(DAY, -10, @Today), 28, 120000, 'Booked'),
    (3, 8,  DATEADD(DAY, -10, @Today), 29, 120000, 'Booked'),
    (4, 9,  DATEADD(DAY, -8,  @Today), 27, 65000, 'Booked'),
    (4, 9,  DATEADD(DAY, -8,  @Today), 28, 65000, 'Booked'),
    (4, 9,  DATEADD(DAY, -8,  @Today), 29, 60000, 'Booked'),
    (5, 13, DATEADD(DAY, -6,  @Today), 27, 90000, 'Booked'),
    (5, 13, DATEADD(DAY, -6,  @Today), 28, 90000, 'Booked'),
    (5, 13, DATEADD(DAY, -6,  @Today), 29, 80000, 'Booked'),
    (6, 15, DATEADD(DAY, -4,  @Today), 27, 80000, 'Booked'),
    (6, 15, DATEADD(DAY, -4,  @Today), 28, 80000, 'Booked'),
    (6, 15, DATEADD(DAY, -4,  @Today), 29, 80000, 'Booked'),
    (6, 15, DATEADD(DAY, -4,  @Today), 30, 80000, 'Booked'),
    (7, 20, DATEADD(DAY, -3,  @Today), 27, 140000, 'Booked'),
    (7, 20, DATEADD(DAY, -3,  @Today), 28, 140000, 'Booked'),
    (7, 20, DATEADD(DAY, -3,  @Today), 29, 140000, 'Booked'),
    (8, 2,  DATEADD(DAY, -2,  @Today), 25, 75000, 'Booked'),
    (8, 2,  DATEADD(DAY, -2,  @Today), 26, 75000, 'Booked');

-- Invoices for those 8 bookings
INSERT INTO booking.Invoices (InvoiceCode, BookingID, BranchID, InvoiceDate, CourtSubtotal, PosSubtotal, RentalSubtotal, MemberDiscount, PaidAmount, PaymentStatus)
VALUES
    ('INV-20261205-00001', 1, 1, DATEADD(DAY, -14, @Today), 140000, 20000, 0,     0,     0, 'Unpaid'),
    ('INV-20261207-00002', 2, 1, DATEADD(DAY, -12, @Today), 280000, 30000, 50000, 14000, 0, 'Unpaid'),
    ('INV-20261209-00003', 3, 1, DATEADD(DAY, -10, @Today), 360000, 0,     0,     36000, 0, 'Unpaid'),
    ('INV-20261211-00004', 4, 2, DATEADD(DAY, -8,  @Today), 190000, 15000, 0,     9500,  0, 'Unpaid'),
    ('INV-20261213-00005', 5, 2, DATEADD(DAY, -6,  @Today), 260000, 0,     50000, 39000, 0, 'Unpaid'),
    ('INV-20261215-00006', 6, 3, DATEADD(DAY, -4,  @Today), 320000, 30000, 0,     32000, 0, 'Unpaid'),
    ('INV-20261216-00007', 7, 3, DATEADD(DAY, -3,  @Today), 420000, 0,     0,     63000, 0, 'Unpaid'),
    ('INV-20261217-00008', 8, 1, DATEADD(DAY, -2,  @Today), 150000, 10000, 0,     0,     0, 'Unpaid');

-- Insert POS Items for seed invoices (Trigger will auto-deduct stock & sync PosSubtotal!)
INSERT INTO pos.InvoiceProductItems (InvoiceID, ProductID, Quantity, UnitPrice, AddedByStaffID)
VALUES
    (1, 1, 2, 10000, 4),
    (2, 2, 2, 15000, 4),
    (4, 7, 1, 15000, 5),
    (6, 10, 2, 15000, 6),
    (8, 1, 1, 10000, 4);

-- Insert Payments (Trigger will auto-mark Invoices as Paid!)
INSERT INTO booking.Payments (InvoiceID, TransactionType, PaymentMethod, Amount, Status, TransactionRef, ProcessedByStaffID, PaidAt)
SELECT InvoiceID, 'Payment', 'BankTransfer', FinalAmount, 'Completed', 'SEED-' + InvoiceCode, 4, CreatedAt
FROM booking.Invoices;

-- Insert Sample Reviews across all 3 branches
INSERT INTO customer.Reviews (BookingID, CustomerID, BranchID, CourtID, Rating, Comment)
VALUES
    (1, 1, 1, 1,  5, N'Thảm Yonex rất êm, ánh sáng không bị chói mắt!'),
    (2, 2, 1, 6,  5, N'Sân VIP có điều hòa mát lạnh, đặt lịch online rất tiện.'),
    (3, 3, 1, 8,  4, N'Sân thi đấu rộng rãi, giờ vàng hơi đông nhưng lễ tân nhanh nhẹn.'),
    (4, 2, 2, 9,  4, N'Cơ sở Cầu Giấy sạch sẽ, gửi xe rộng.'),
    (5, 4, 2, 13, 5, N'Rất thích quyền Play-Now-Pay-Later của hạng Platinum!'),
    (6, 3, 3, 15, 5, N'Cơ sở Quận 7 cực đẹp, nhân viên nhiệt tình.'),
    (7, 4, 3, 20, 5, N'Sân thi đấu PMH đỉnh nhất khu vực!');

-- Seed 2 upcoming Confirmed bookings for tomorrow (useful for Staff Live Board & Demo)
DECLARE @Tomorrow DATE = DATEADD(DAY, 1, @Today);
INSERT INTO booking.Bookings (BookingCode, BranchID, CustomerID, GuestName, GuestPhone, BookingChannel, PaymentTerm, Status, TotalCourtAmount)
VALUES
    ('SS-UPCOMING-00001', 1, 3, N'Lê Minh Cường', '0901000003', 'Online', 'PayLater', 'Confirmed', 140000),
    ('SS-UPCOMING-00002', 1, NULL, N'Khách Minh Tuấn', '0912345678', 'Online', 'Prepaid', 'Confirmed', 140000);

INSERT INTO booking.BookingSlots (BookingID, CourtID, PlayDate, SlotID, UnitPrice, SlotStatus)
VALUES
    (9,  1, @Tomorrow, 25, 70000, 'Booked'),
    (9,  1, @Tomorrow, 26, 70000, 'Booked'),
    (10, 2, @Tomorrow, 27, 70000, 'Booked'),
    (10, 2, @Tomorrow, 28, 70000, 'Booked');

INSERT INTO booking.Invoices (InvoiceCode, BookingID, BranchID, InvoiceDate, CourtSubtotal, MemberDiscount, PaidAmount, PaymentStatus)
VALUES
    ('INV-UPCOMING-00001', 9,  1, @Today, 140000, 14000, 0, 'Unpaid'),
    ('INV-UPCOMING-00002', 10, 1, @Today, 140000, 0,     0, 'Unpaid');

INSERT INTO booking.Payments (InvoiceID, TransactionType, PaymentMethod, Amount, Status, TransactionRef)
VALUES (10, 'Payment', 'BankTransfer', 140000, 'Completed', 'SEED-UPCOMING-2');
GO
