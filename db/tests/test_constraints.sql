-- ============================================================================
-- ShuttleSlot DB - db/tests/test_constraints.sql
-- [OWNED BY MEMBER C] - Negative Constraint & Trigger Verification Script
-- Run in SSMS to prove CHECK, UNIQUE, FK, Filtered Unique Index & Trigger work!
-- ============================================================================
USE [ShuttleSlotDB];
GO

SET NOCOUNT ON;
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
    INSERT INTO customer.Reviews (BookingID, CustomerID, BranchID, CourtID, Rating, Comment)
    VALUES (9, 3, 1, 1, 6, N'Invalid 6 stars');
    PRINT '[FAIL] Test 2: Rating=6 was unexpectedly allowed!';
END TRY
BEGIN CATCH
    PRINT '[PASS] Test 2: Caught invalid Rating=6 -> ' + ERROR_MESSAGE();
END CATCH;

-- Test 3: Hard delete Court with bookings must fail trg_Courts_PreventHardDelete (50011)
BEGIN TRY
    DELETE FROM org.Courts WHERE CourtID = 1;
    PRINT '[FAIL] Test 3: Hard delete of booked court was unexpectedly allowed!';
END TRY
BEGIN CATCH
    PRINT '[PASS] Test 3: Caught hard delete -> ' + ERROR_MESSAGE();
END CATCH;

-- Test 4: Negative WalletBalance must fail CK_Customers_Wallet
BEGIN TRY
    UPDATE customer.Customers SET WalletBalance = -1000 WHERE CustomerID = 1;
    PRINT '[FAIL] Test 4: Negative wallet balance was unexpectedly allowed!';
END TRY
BEGIN CATCH
    PRINT '[PASS] Test 4: Caught negative wallet -> ' + ERROR_MESSAGE();
END CATCH;

-- Test 5: Duplicate (BranchID, SKU) must fail UQ_Products_BranchSKU (Error 2627)
BEGIN TRY
    BEGIN TRAN;
    INSERT INTO pos.Products (BranchID, SKU, ProductName, Category, ItemKind, UnitPrice, StockQuantity, ReorderLevel)
    VALUES (1, 'BEV-AQUA', N'Duplicate SKU Test', 'Beverage', 'Consumable', 10000, 5, 2);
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

PRINT '=== CONSTRAINT VERIFICATION COMPLETED ===';
GO
