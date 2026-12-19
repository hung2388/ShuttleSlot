-- ============================================================================
-- ShuttleSlot DB - 08b_extra_sample_data.sql
-- [OWNED BY MEMBER B] - Extra Sample Data (Idempotent / Safe to re-run)
-- Follow the IF NOT EXISTS templates below to add extra products & vouchers!
-- ============================================================================
USE [ShuttleSlotDB];
GO

SET NOCOUNT ON;

-- Extra POS Products (Member B can add more rows following this exact pattern)
IF NOT EXISTS (SELECT 1 FROM pos.Products WHERE BranchID = 1 AND SKU = 'BEV-POCARI')
    INSERT INTO pos.Products (BranchID, SKU, ProductName, Category, ItemKind, UnitPrice, StockQuantity, ReorderLevel)
    VALUES (1, 'BEV-POCARI', N'Nước bù khoáng Pocari Sweat 500ml', 'Beverage', 'Consumable', 20000, 45, 10);

IF NOT EXISTS (SELECT 1 FROM pos.Products WHERE BranchID = 1 AND SKU = 'ACC-GRIP')
    INSERT INTO pos.Products (BranchID, SKU, ProductName, Category, ItemKind, UnitPrice, StockQuantity, ReorderLevel)
    VALUES (1, 'ACC-GRIP', N'Quấn cán vợt Yonex AC102EX', 'Accessory', 'Consumable', 35000, 30, 5);

IF NOT EXISTS (SELECT 1 FROM pos.Products WHERE BranchID = 2 AND SKU = 'BEV-POCARI')
    INSERT INTO pos.Products (BranchID, SKU, ProductName, Category, ItemKind, UnitPrice, StockQuantity, ReorderLevel)
    VALUES (2, 'BEV-POCARI', N'Nước bù khoáng Pocari Sweat 500ml', 'Beverage', 'Consumable', 20000, 40, 10);

-- Extra Vouchers
IF NOT EXISTS (SELECT 1 FROM booking.Vouchers WHERE VoucherCode = 'STUDENT10')
    INSERT INTO booking.Vouchers (VoucherCode, Description, DiscountType, DiscountValue, MaxDiscountAmount, MinOrderAmount, ValidFrom, ValidTo, MaxUsage, UsagePerUser)
    VALUES ('STUDENT10', N'Ưu đãi sinh viên giảm 10% tối đa 30k', 'Percent', 10, 30000, 80000, '2026-01-01', '2027-12-31', 500, 3);

GO
