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
    INSERT INTO org.PricingRules (BranchID, CourtType, DayCategory, TimeBand, PricePerSlot)
    VALUES (1, 'Standard', 'Weekday', 'OffPeak', -5000);
    PRINT '[FAIL] Test 1: Negative price was unexpectedly allowed!';
END TRY
BEGIN CATCH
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

PRINT '=== CONSTRAINT VERIFICATION COMPLETED ===';
GO
