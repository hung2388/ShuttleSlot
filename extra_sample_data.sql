-- ============================================================================
-- ShuttleSlot DB - 08b_extra_sample_data.sql
-- [OWNED BY MEMBER B] - Extra Sample Data (Idempotent / Safe to re-run)
-- Distinct per-branch POS inventories (Branches 1, 2, 3) + QA/QC Vouchers
-- Aligned to pos.Products CHECK constraints:
--   Category: 'Beverage', 'Shuttlecock', 'Accessory', 'RentalGear'
--   ItemKind: 'Consumable', 'Rental'
-- ============================================================================
USE [ShuttleSlotDB];
GO

SET NOCOUNT ON;

DECLARE @Products TABLE (
    BranchID       INT,
    SKU            NVARCHAR(32),
    ProductName    NVARCHAR(150),
    Category       NVARCHAR(50),
    ItemKind       NVARCHAR(30),
    UnitPrice      DECIMAL(18,2),
    StockQuantity  INT,
    ReorderLevel   INT
);

INSERT INTO @Products (BranchID, SKU, ProductName, Category, ItemKind, UnitPrice, StockQuantity, ReorderLevel)
VALUES
    -- ================= BRANCH 1 (Flagship / Core Hub - 16 items) ==============
    (1, 'BEV-POCARI',     N'Nước bù khoáng Pocari Sweat 500ml',           'Beverage',    'Consumable', 20000,  45, 10),
    (1, 'BEV-REVIVE',     N'Nước điện giải Revive Chanh Muối 390ml',        'Beverage',    'Consumable', 15000,  60, 15),
    (1, 'BEV-AQUARIUS',   N'Nước uống vận động Aquarius 390ml',            'Beverage',    'Consumable', 15000,  50, 12),
    (1, 'BEV-LAVIE-500',  N'Nước khoáng thiên nhiên La Vie 500ml',         'Beverage',    'Consumable', 10000, 100, 25),
    (1, 'BEV-RED-BULL',   N'Nước tăng lực Red Bull Thái 250ml',            'Beverage',    'Consumable', 18000,  40, 10),
    (1, 'BEV-MATCHA-LT',  N'Trà Matcha Latte đóng chai 350ml',             'Beverage',    'Consumable', 28000,  25,  6),
    (1, 'SHT-YONEX-AS50', N'Ống cầu lông Yonex Aerosensa 50 (12 trái)',    'Shuttlecock', 'Consumable',780000,  18,  4),
    (1, 'SHT-YONEX-AS30', N'Ống cầu lông Yonex Aerosensa 30 (12 trái)',    'Shuttlecock', 'Consumable',620000,  24,  5),
    (1, 'SHT-VICTOR-NCS', N'Ống cầu lông Victor NCS Pro (12 trái)',        'Shuttlecock', 'Consumable',540000,  20,  5),
    (1, 'ACC-GRIP',       N'Quấn cán vợt Yonex AC102EX (1 cái)',            'Accessory',   'Consumable', 35000,  30,  5),
    (1, 'ACC-GRIP-3PK',   N'Vỉ 3 quấn cán Yonex AC102EX-3',                'Accessory',   'Consumable', 95000,  22,  5),
    (1, 'ACC-TOWEL',      N'Khăn thể thao thấm hút mồ hôi Mizuno',         'Accessory',   'Consumable', 65000,  28,  6),
    (1, 'SNK-BANANA',     N'Chuối chuông tiếp năng lượng (1 quả)',          'Accessory',   'Consumable',  8000,  40, 10),
    (1, 'SNK-ENERGY-BAR', N'Thanh năng lượng ngũ cốc vị hạt',              'Accessory',   'Consumable', 32000,  35,  8),
    (1, 'RNT-RACKET-PRO', N'Thuê vợt cầu lông Yonex Astrox (1 lượt)',      'RentalGear',  'Rental',     40000,  12,  3),
    (1, 'SVC-STRING-LAB', N'Dịch vụ đan cước lấy nhanh (không bao cước)',  'Accessory',   'Consumable', 60000,  99,  1),

    -- ================= BRANCH 2 (Performance / Pro Shop - 14 items) =========
    (2, 'BEV-POCARI',     N'Nước bù khoáng Pocari Sweat 500ml',           'Beverage',    'Consumable', 20000,  40, 10),
    (2, 'BEV-ELECTRO-900',N'Nước bù khoáng ion 900ml (Chai lớn)',          'Beverage',    'Consumable', 32000,  30,  8),
    (2, 'BEV-BCAA-CAN',   N'Nước uống bổ sung BCAA vị đào 330ml',          'Beverage',    'Consumable', 38000,  26,  6),
    (2, 'SHT-YONEX-AS50', N'Ống cầu lông Yonex Aerosensa 50 (12 trái)',    'Shuttlecock', 'Consumable',780000,  15,  4),
    (2, 'SHT-LN-A60',     N'Ống cầu lông Lining A+60 (12 trái)',           'Shuttlecock', 'Consumable',590000,  16,  4),
    (2, 'STR-BG66-ULT',   N'Cước đan vợt Yonex BG66 Ultimax',              'Accessory',   'Consumable',145000,  35,  8),
    (2, 'STR-EXBOLT-63',  N'Cước đan vợt Yonex Exbolt 63',                 'Accessory',   'Consumable',185000,  20,  5),
    (2, 'STR-LN-N65',     N'Cước đan vợt Lining No.1 (0.65mm)',            'Accessory',   'Consumable',135000,  25,  6),
    (2, 'ACC-GRIP-WET',   N'Quấn cán chống trượt Victor GR262',            'Accessory',   'Consumable', 38000,  32,  8),
    (2, 'APP-SHIRT-DRY',  N'Áo cầu lông thể thao thoáng khí (Size L)',      'Accessory',   'Consumable',240000,  14,  3),
    (2, 'APP-SOCK-PRO',   N'Tất cầu lông đệm dày Yonex 19112',             'Accessory',   'Consumable', 85000,  28,  6),
    (2, 'SHO-CUSHION-R',  N'Thuê giày cầu lông khử khuẩn (1 lượt)',        'RentalGear',  'Rental',     45000,  10,  2),
    (2, 'SUP-MAGNESIUM',  N'Phấn/Gel khô tăng ma sát tay cầu lông',         'Accessory',   'Consumable', 75000,  18,  4),
    (2, 'SNK-PROTEIN',    N'Bánh protein thanh vị socola (60g)',           'Accessory',   'Consumable', 45000,  24,  6),

    -- ================= BRANCH 3 (Community / Budget Court - 12 items) =======
    (3, 'BEV-REVIVE',     N'Nước điện giải Revive Chanh Muối 390ml',        'Beverage',    'Consumable', 15000,  55, 15),
    (3, 'BEV-TEA-BOTTLE', N'Trà xanh không độ 455ml',                      'Beverage',    'Consumable', 12000,  70, 20),
    (3, 'BEV-LAVIE-500',  N'Nước khoáng thiên nhiên La Vie 500ml',         'Beverage',    'Consumable', 10000,  90, 20),
    (3, 'SHT-VINA-77',    N'Ống cầu lông Vina Star 77 (12 trái)',          'Shuttlecock', 'Consumable',310000,  30,  8),
    (3, 'SHT-HP-88',      N'Ống cầu lông Hải Phòng 88 (12 trái)',          'Shuttlecock', 'Consumable',290000,  28,  8),
    (3, 'SHT-SINGLE-3PK', N'Vỉ 3 quả cầu tập luyện (dùng cho khách lẻ)',    'Shuttlecock', 'Consumable', 82000,  36, 10),
    (3, 'ACC-GRIP-ECO',   N'Quấn cán cao su cơ bản (1 cái)',               'Accessory',   'Consumable', 18000,  50, 12),
    (3, 'ACC-WRISTBAND',  N'Băng cổ tay thể thao co giãn (1 cặp)',          'Accessory',   'Consumable', 25000,  30,  8),
    (3, 'SNK-BREAD-ROLL', N'Bánh mì ngọt đóng gói sẵn',                    'Accessory',   'Consumable', 15000,  32,  8),
    (3, 'SNK-PEANUT-BAR', N'Kẹo đậu phộng giòn (gói nhỏ)',                 'Accessory',   'Consumable', 12000,  45, 10),
    (3, 'RNT-RACKET-STD', N'Thuê vợt cầu lông phổ thông (1 lượt)',         'RentalGear',  'Rental',     25000,  16,  4),
    (3, 'ACC-TAPE-HEAD',  N'Băng bảo vệ khung vợt trong suốt',             'Accessory',   'Consumable', 22000,  25,  6);

INSERT INTO pos.Products (BranchID, SKU, ProductName, Category, ItemKind, UnitPrice, StockQuantity, ReorderLevel)
SELECT
    p.BranchID, p.SKU, p.ProductName, p.Category, p.ItemKind, p.UnitPrice, p.StockQuantity, p.ReorderLevel
FROM @Products p
WHERE NOT EXISTS (
    SELECT 1
    FROM pos.Products existing
    WHERE existing.BranchID = p.BranchID
      AND existing.SKU = p.SKU
);

-- Đồng bộ lại cấu hình/giá/ngưỡng cho các mã đã tồn tại nếu chạy lại file
UPDATE existing
SET
    existing.ProductName  = p.ProductName,
    existing.Category     = p.Category,
    existing.ItemKind     = p.ItemKind,
    existing.UnitPrice    = p.UnitPrice,
    existing.ReorderLevel = p.ReorderLevel
FROM pos.Products existing
INNER JOIN @Products p
    ON existing.BranchID = p.BranchID
   AND existing.SKU = p.SKU;

DECLARE @Vouchers TABLE (
    VoucherCode     NVARCHAR(32),
    Description     NVARCHAR(255),
    DiscountType    NVARCHAR(20),
    DiscountValue   DECIMAL(18,2),
    MaxDiscountAmt  DECIMAL(18,2),
    MinOrderAmount  DECIMAL(18,2),
    ValidFrom       DATETIME2,
    ValidTo         DATETIME2,
    MaxUsage        INT,
    UsagePerUser    INT
);

INSERT INTO @Vouchers (
    VoucherCode, Description, DiscountType, DiscountValue, MaxDiscountAmt,
    MinOrderAmount, ValidFrom, ValidTo, MaxUsage, UsagePerUser
)
VALUES
    -- Baseline user sample
    ('STUDENT10',     N'Ưu đãi sinh viên giảm 10% tối đa 30k',             'Percent', 10,  30000,  80000, '2026-01-01', '2027-12-31', 500, 3),

    -- QA/QC Happy Path (Percent & Fixed)
    ('QA_PCT15',      N'[QA/QC] Giảm 15% tối đa 50k, đơn từ 100k',          'Percent', 15,  50000, 100000, '2026-01-01', '2027-12-31', 200, 2),
    ('QA_FIX20K',     N'[QA/QC] Giảm cố định 20k, đơn từ 70k',             'Fixed',   20000, 20000,  70000, '2026-01-01', '2027-12-31', 200, 2),
    ('QA_CAP_TEST',   N'[QA/QC] Test trần giảm giá 50% max 40k',            'Percent', 50,  40000,  50000, '2026-01-01', '2027-12-31', 100, 5),

    -- QA/QC Boundary & Negative Cases
    ('QA_MIN500K',    N'[QA/QC] Test ngưỡng đơn tối thiểu 500k (giảm 80k)', 'Fixed',   80000, 80000, 500000, '2026-01-01', '2027-12-31', 100, 1),
    ('QA_ONCE_ONLY',  N'[QA/QC] Test giới hạn 1 lần/user (giảm 25k)',      'Fixed',   25000, 25000,      0, '2026-01-01', '2027-12-31',  50, 1),
    ('QA_EXPIRED',    N'[QA/QC] Voucher đã hết hạn (expect reject)',       'Percent', 20,  50000,      0, '2025-01-01', '2025-12-31', 100, 1),
    ('QA_NOT_YET',    N'[QA/QC] Voucher chưa tới hiệu lực (expect reject)','Fixed',   30000, 30000, 100000, '2028-01-01', '2028-12-31', 100, 1),
    ('QA_QUOTA_0',    N'[QA/QC] Voucher giới hạn 1 lượt sử dụng',       'Percent', 10,  20000,      0, '2026-01-01', '2027-12-31',   1, 1);

INSERT INTO booking.Vouchers (
    VoucherCode, Description, DiscountType, DiscountValue, MaxDiscountAmount,
    MinOrderAmount, ValidFrom, ValidTo, MaxUsage, UsagePerUser
)
SELECT
    v.VoucherCode, v.Description, v.DiscountType, v.DiscountValue, v.MaxDiscountAmt,
    v.MinOrderAmount, v.ValidFrom, v.ValidTo, v.MaxUsage, v.UsagePerUser
FROM @Vouchers v
WHERE NOT EXISTS (
    SELECT 1
    FROM booking.Vouchers existing
    WHERE existing.VoucherCode = v.VoucherCode
);

-- Đồng bộ thông tin cấu hình voucher khi chạy lại (không ghi đè UsedCount)
UPDATE existing
SET
    existing.Description       = v.Description,
    existing.DiscountType      = v.DiscountType,
    existing.DiscountValue     = v.DiscountValue,
    existing.MaxDiscountAmount = v.MaxDiscountAmt,
    existing.MinOrderAmount    = v.MinOrderAmount,
    existing.ValidFrom         = v.ValidFrom,
    existing.ValidTo           = v.ValidTo,
    existing.MaxUsage          = v.MaxUsage,
    existing.UsagePerUser      = v.UsagePerUser
FROM booking.Vouchers existing
INNER JOIN @Vouchers v
    ON existing.VoucherCode = v.VoucherCode;

GO
```[cite: 9]