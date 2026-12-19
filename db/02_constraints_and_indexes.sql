-- ============================================================================
-- ShuttleSlot DB - 02_constraints_and_indexes.sql
-- Demonstrates ALTER TABLE ADD CONSTRAINT + B-Tree, Filtered Unique & Covering Indexes
-- ============================================================================
USE [ShuttleSlotDB];
GO

SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
GO

-- 1. Additional Constraints via ALTER TABLE (Syllabus: ALTER + CHECK/UNIQUE)
ALTER TABLE customer.Customers
    ADD CONSTRAINT CK_Customers_PhoneFormat
    CHECK (LEN(Phone) >= 9 AND Phone NOT LIKE '%[^0-9+]%');
GO

ALTER TABLE booking.Bookings
    ADD CONSTRAINT CK_Bookings_GuestPhoneFormat
    CHECK (LEN(GuestPhone) >= 9 AND GuestPhone NOT LIKE '%[^0-9+]%');
GO

ALTER TABLE org.Branches
    ADD CONSTRAINT CK_Branches_PhoneFormat
    CHECK (LEN(Phone) >= 9 AND Phone NOT LIKE '%[^0-9+- ]%');
GO

-- Filtered Unique Index for nullable Email (allows multiple NULLs, enforces unique non-NULL emails)
CREATE UNIQUE NONCLUSTERED INDEX UX_Customers_Email_NotNull
    ON customer.Customers(Email)
    WHERE Email IS NOT NULL;
GO

-- ============================================================================
-- 2. CORE ANTI-DOUBLE-BOOKING FILTERED UNIQUE INDEX
-- Guarantees physically impossible double booking on (CourtID, PlayDate, SlotID)
-- ============================================================================
CREATE UNIQUE NONCLUSTERED INDEX UX_BookingSlots_NoDoubleBook
    ON booking.BookingSlots(CourtID, PlayDate, SlotID)
    WHERE SlotStatus IN ('Held', 'Booked');
GO

-- ============================================================================
-- 3. Covering & Composite Non-Clustered B-Tree Indexes
-- ============================================================================

-- Covering index for full-day court grid rendering (eliminates Key Lookups)
CREATE NONCLUSTERED INDEX IX_BookingSlots_DateStatus_Cover
    ON booking.BookingSlots(PlayDate, SlotStatus, CourtID)
    INCLUDE (SlotID, BookingID, UnitPrice);
GO

-- Staff Live Board & Branch Status listing
CREATE NONCLUSTERED INDEX IX_Bookings_BranchStatusDate
    ON booking.Bookings(BranchID, Status, CreatedAt DESC)
    INCLUDE (BookingCode, CustomerID, GuestPhone, TotalCourtAmount, PaymentTerm, NeedsReassignment);
GO

-- Guest Phone Lookup (Lookup bookings without login or BookingCode)
CREATE NONCLUSTERED INDEX IX_Bookings_GuestPhone
    ON booking.Bookings(GuestPhone, CreatedAt DESC)
    INCLUDE (BookingCode, BranchID, Status, TotalCourtAmount, NeedsReassignment);
GO

-- Filtered Index exclusively for pending-payment hold cleanup
CREATE NONCLUSTERED INDEX IX_Bookings_PendingHold
    ON booking.Bookings(HoldExpiresAt)
    WHERE Status = 'PendingPayment';
GO

-- Covering Index for Manager Analytics & Revenue queries
CREATE NONCLUSTERED INDEX IX_Invoices_BranchDate_Cover
    ON booking.Invoices(BranchID, PaymentStatus, InvoiceDate)
    INCLUDE (CourtSubtotal, PosSubtotal, RentalSubtotal, FinalAmount, PaidAmount);
GO

-- Payments reconciliation
CREATE NONCLUSTERED INDEX IX_Payments_InvoicePaidAt
    ON booking.Payments(InvoiceID, TransactionType, Status)
    INCLUDE (Amount, PaymentMethod, PaidAt);
GO

-- VIP Customer Leaderboard
CREATE NONCLUSTERED INDEX IX_Customers_TierSpent
    ON customer.Customers(TierID, TotalSpent DESC)
    INCLUDE (FullName, LoyaltyPoints, WalletBalance);
GO

-- Maintenance overlap checks
CREATE NONCLUSTERED INDEX IX_CourtMaintenance_CourtDateStatus
    ON org.CourtMaintenance(CourtID, MaintenanceDate, Status)
    INCLUDE (StartSlotID, EndSlotID);
GO
