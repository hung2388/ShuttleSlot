-- ============================================================================
-- ShuttleSlot DB - db/tests/test_constraints.sql
-- [OWNED BY MEMBER C] - Negative Constraint & Trigger Verification Script
-- Run in SSMS to prove CHECK, UNIQUE, FK, Filtered Unique Index & Trigger work!
-- ============================================================================
USE [ShuttleSlotDB];
GO

SET NOCOUNT ON;
SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
GO
PRINT '=== STARTING CONSTRAINT VERIFICATION SUITE (MEMBER C) ===';

-- Test 1: Negative PricePerSlot must fail CK_PricingRules_Price
BEGIN TRY
    BEGIN TRAN;
    UPDATE TOP (1) org.PricingRules SET PricePerSlot = -5000;
    ROLLBACK TRAN;
    PRINT '[FAIL] Test 1: Negative price was unexpectedly allowed!';
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRAN;
    PRINT '[PASS] Test 1: Caught negative price -> ' + ERROR_MESSAGE();
END CATCH;

-- Test 2: Rating outside 1..5 must fail CK_Reviews_Rating
BEGIN TRY
    BEGIN TRAN;
    DECLARE @T2BookingID INT, @T2CustomerID INT, @T2BranchID INT, @T2CourtID INT;
    SELECT TOP (1) @T2BookingID = BookingID, @T2CustomerID = CustomerID, @T2BranchID = BranchID
    FROM booking.Bookings
    WHERE CustomerID IS NOT NULL
      AND NOT EXISTS (SELECT 1 FROM customer.Reviews AS r WHERE r.BookingID = booking.Bookings.BookingID)
    ORDER BY BookingID DESC;
    SELECT TOP (1) @T2CourtID = CourtID FROM org.Courts WHERE BranchID = @T2BranchID;

    INSERT INTO customer.Reviews (BookingID, CustomerID, BranchID, CourtID, Rating, Comment)
    VALUES (@T2BookingID, @T2CustomerID, @T2BranchID, @T2CourtID, 6, N'Invalid 6 stars');
    ROLLBACK TRAN;
    PRINT '[FAIL] Test 2: Rating=6 was unexpectedly allowed!';
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRAN;
    PRINT '[PASS] Test 2: Caught invalid Rating=6 -> ' + ERROR_MESSAGE();
END CATCH;

-- Test 3: Hard delete Court with bookings must fail trg_Courts_PreventHardDelete (50011)
BEGIN TRY
    BEGIN TRAN;
    DECLARE @T3CourtID INT = (SELECT TOP (1) CourtID FROM booking.BookingSlots ORDER BY BookingSlotID);
    DELETE FROM org.Courts WHERE CourtID = @T3CourtID;
    ROLLBACK TRAN;
    PRINT '[FAIL] Test 3: Hard delete of booked court was unexpectedly allowed!';
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRAN;
    PRINT '[PASS] Test 3: Caught hard delete -> ' + ERROR_MESSAGE();
END CATCH;

-- Test 4: Negative WalletBalance must fail CK_Customers_Wallet
BEGIN TRY
    BEGIN TRAN;
    UPDATE TOP (1) customer.Customers SET WalletBalance = -1000;
    ROLLBACK TRAN;
    PRINT '[FAIL] Test 4: Negative wallet balance was unexpectedly allowed!';
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRAN;
    PRINT '[PASS] Test 4: Caught negative wallet -> ' + ERROR_MESSAGE();
END CATCH;

-- Test 5: Duplicate (BranchID, SKU) must fail UQ_Products_BranchSKU (Error 2627)
BEGIN TRY
    BEGIN TRAN;
    DECLARE @T5BranchID INT, @T5SKU VARCHAR(30);
    SELECT TOP (1) @T5BranchID = BranchID, @T5SKU = SKU FROM pos.Products ORDER BY ProductID;
    INSERT INTO pos.Products (BranchID, SKU, ProductName, Category, ItemKind, UnitPrice, StockQuantity, ReorderLevel)
    VALUES (@T5BranchID, @T5SKU, N'Duplicate SKU Test', 'Beverage', 'Consumable', 10000, 5, 2);
    ROLLBACK TRAN;
    PRINT '[FAIL] Test 5: Duplicate SKU on same branch was unexpectedly allowed!';
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRAN;
    PRINT '[PASS] Test 5: Caught UNIQUE violation UQ_Products_BranchSKU (Err ' + CAST(ERROR_NUMBER() AS VARCHAR(10)) + ') -> ' + ERROR_MESSAGE();
END CATCH;

-- Test 6: Non-existent BranchID must fail FK_Courts_Branch (Error 547)
BEGIN TRY
    BEGIN TRAN;
    INSERT INTO org.Courts (BranchID, CourtCode, CourtName, CourtType, SurfaceType)
    VALUES (999999, 'FK-ERR', N'Invalid Branch Court', 'Standard', 'PVC');
    ROLLBACK TRAN;
    PRINT '[FAIL] Test 6: Invalid BranchID foreign key was unexpectedly allowed!';
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRAN;
    PRINT '[PASS] Test 6: Caught FK violation FK_Courts_Branch (Err ' + CAST(ERROR_NUMBER() AS VARCHAR(10)) + ') -> ' + ERROR_MESSAGE();
END CATCH;

-- Test 7: Duplicate active (CourtID, PlayDate, SlotID) must fail Filtered Unique Index UX_BookingSlots_NoDoubleBook (Error 2601)
BEGIN TRY
    BEGIN TRAN;
    DECLARE @ExistingBookingID INT, @ExistingCourtID INT, @ExistingPlayDate DATE, @ExistingSlotID INT;
    SELECT TOP (1)
        @ExistingBookingID = BookingID,
        @ExistingCourtID   = CourtID,
        @ExistingPlayDate  = PlayDate,
        @ExistingSlotID    = SlotID
    FROM booking.BookingSlots
    WHERE SlotStatus IN ('Held', 'Booked')
    ORDER BY BookingSlotID;

    IF @ExistingBookingID IS NULL
    BEGIN
        ROLLBACK TRAN;
        PRINT '[FAIL] Test 7: No active BookingSlot found to verify UX_BookingSlots_NoDoubleBook!';
    END
    ELSE
    BEGIN
        INSERT INTO booking.BookingSlots (BookingID, CourtID, PlayDate, SlotID, UnitPrice, SlotStatus)
        VALUES (@ExistingBookingID, @ExistingCourtID, @ExistingPlayDate, @ExistingSlotID, 70000, 'Booked');
        ROLLBACK TRAN;
        PRINT '[FAIL] Test 7: Duplicate active BookingSlot was unexpectedly allowed!';
    END
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRAN;
    PRINT '[PASS] Test 7: Caught Filtered Unique Index UX_BookingSlots_NoDoubleBook (Err ' + CAST(ERROR_NUMBER() AS VARCHAR(10)) + ') -> ' + ERROR_MESSAGE();
END CATCH;

-- Test 8: POS oversell must fail Trigger pos.trg_InvoiceProductItems_AfterChange (50010 INSUFFICIENT_STOCK)
BEGIN TRY
    DECLARE @T8InvoiceID INT, @T8ProductID INT, @T8StockBefore INT, @T8StockAfter INT;
    SELECT TOP (1) @T8InvoiceID = InvoiceID FROM booking.Invoices ORDER BY InvoiceID;
    SELECT TOP (1) @T8ProductID = ProductID, @T8StockBefore = StockQuantity
    FROM pos.Products
    WHERE ItemKind = 'Consumable' AND IsDeleted = 0
    ORDER BY ProductID;

    BEGIN TRAN;
    INSERT INTO pos.InvoiceProductItems (InvoiceID, ProductID, Quantity, UnitPrice)
    VALUES (@T8InvoiceID, @T8ProductID, @T8StockBefore + 9999, 10000);
    ROLLBACK TRAN;
    PRINT '[FAIL] Test 8: POS oversell was unexpectedly allowed!';
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRAN;
    SELECT @T8StockAfter = StockQuantity FROM pos.Products WHERE ProductID = @T8ProductID;
    IF @T8StockAfter = @T8StockBefore
        PRINT '[PASS] Test 8: Caught POS oversell (Err ' + CAST(ERROR_NUMBER() AS VARCHAR(10)) + ') & stock unchanged -> ' + ERROR_MESSAGE();
    ELSE
        PRINT '[FAIL] Test 8: Stock mutated after rollback!';
END CATCH;

-- Test 9: Multi-statement Transaction Rollback atomicity (valid INSERT rolled back after FK error)
DECLARE @T9BranchID INT = (SELECT TOP (1) BranchID FROM org.Branches ORDER BY BranchID);
DECLARE @T9ProbeCode VARCHAR(20) = 'ROLLBACK-PROBE';
BEGIN TRY
    BEGIN TRAN;
    INSERT INTO org.Courts (BranchID, CourtCode, CourtName, CourtType, SurfaceType)
    VALUES (@T9BranchID, @T9ProbeCode, N'Rollback Test Court', 'Standard', 'PVC');

    -- Force FK error inside the same transaction
    INSERT INTO org.Courts (BranchID, CourtCode, CourtName, CourtType, SurfaceType)
    VALUES (999999, 'ROLLBACK-FAIL', N'Invalid Branch Court', 'Standard', 'PVC');
    COMMIT TRAN;
    PRINT '[FAIL] Test 9: Multi-statement invalid transaction unexpectedly committed!';
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRAN;
    IF NOT EXISTS (SELECT 1 FROM org.Courts WHERE CourtCode = @T9ProbeCode)
        PRINT '[PASS] Test 9: Multi-statement rollback verified (no partial row persisted) -> ' + ERROR_MESSAGE();
    ELSE
        PRINT '[FAIL] Test 9: Partial row persisted after rollback!';
END CATCH;

PRINT '=== CONSTRAINT VERIFICATION COMPLETED ===';
GO
