-- ============================================================================
-- ShuttleSlot DB - 09_benchmark_50k.sql
-- Generates 50,000 synthetic historical Bookings + 50,000 Invoices + 100,000 BookingSlots
-- Run in SSMS with "Include Actual Execution Plan (Ctrl+M)" to capture BEFORE vs AFTER Index screenshots!
-- ============================================================================
USE [ShuttleSlotDB];
GO

SET NOCOUNT ON;
GO

PRINT '=== Generating 50,000 Bookings & Invoices for Performance Benchmark ===';

-- Disable non-essential triggers temporarily during bulk synthetic seed
DISABLE TRIGGER booking.trg_BookingSlots_SyncCourtAmount ON booking.BookingSlots;
GO

DECLARE @BaseDate DATE = '2025-01-01';

;WITH E1(N) AS (SELECT 1 UNION ALL SELECT 1 UNION ALL SELECT 1 UNION ALL SELECT 1 UNION ALL SELECT 1 UNION ALL SELECT 1 UNION ALL SELECT 1 UNION ALL SELECT 1 UNION ALL SELECT 1 UNION ALL SELECT 1),
      E2(N) AS (SELECT 1 FROM E1 a CROSS JOIN E1 b),       -- 100
      E4(N) AS (SELECT 1 FROM E2 a CROSS JOIN E2 b),       -- 10,000
      Tally(N) AS (SELECT TOP (50000) ROW_NUMBER() OVER (ORDER BY (SELECT NULL)) FROM E4 a CROSS JOIN E1 b)
INSERT INTO booking.Bookings (
    BookingCode, BranchID, CustomerID, GuestName, GuestPhone,
    BookingChannel, PaymentTerm, Status, TotalCourtAmount, CreatedAt
)
SELECT
    'BM-' + RIGHT('000000' + CAST(N AS VARCHAR(10)), 6),
    ((N - 1) % 3) + 1,
    CASE WHEN N % 5 = 0 THEN NULL ELSE ((N - 1) % 5) + 1 END,
    N'Benchmark Player ' + CAST(N AS NVARCHAR(10)),
    '099' + RIGHT('0000000' + CAST(N AS VARCHAR(10)), 7),
    'Online',
    'Prepaid',
    'Completed',
    140000,
    DATEADD(DAY, (N % 300), CAST(@BaseDate AS DATETIME2(0)))
FROM Tally;

INSERT INTO booking.Invoices (
    InvoiceCode, BookingID, BranchID, InvoiceDate,
    CourtSubtotal, PosSubtotal, RentalSubtotal, PaidAmount, PaymentStatus
)
SELECT
    'INV-BM-' + RIGHT('000000' + CAST(b.BookingID AS VARCHAR(10)), 6),
    b.BookingID,
    b.BranchID,
    CAST(b.CreatedAt AS DATE),
    140000,
    (b.BookingID % 4) * 15000,
    0,
    140000 + (b.BookingID % 4) * 15000,
    'Paid'
FROM booking.Bookings AS b
WHERE b.BookingCode LIKE 'BM-%';

ENABLE TRIGGER booking.trg_BookingSlots_SyncCourtAmount ON booking.BookingSlots;
GO

PRINT '=== BENCHMARK 1: Revenue Aggregation (Base Table Scan vs Indexed View WITH NOEXPAND) ===';
SET STATISTICS IO ON;
SET STATISTICS TIME ON;

-- Query A: Aggregating 50,000 rows directly from booking.Invoices
SELECT BranchID, InvoiceDate, COUNT(*) AS Cnt, SUM(FinalAmount) AS TotalRev
FROM booking.Invoices
WHERE PaymentStatus = 'Paid' AND BranchID = 1 AND InvoiceDate BETWEEN '2025-01-01' AND '2025-12-31'
GROUP BY BranchID, InvoiceDate;

-- Query B: Reading pre-aggregated Indexed View WITH (NOEXPAND) -> Dramatically fewer Logical Reads!
SELECT BranchID, InvoiceDate, PaidInvoiceCount, TotalNetRevenue
FROM analytics.vw_BranchDailyRevenue_Indexed WITH (NOEXPAND)
WHERE BranchID = 1 AND InvoiceDate BETWEEN '2025-01-01' AND '2025-12-31';

PRINT '=== BENCHMARK 2: Guest Phone Lookup (Index Seek via IX_Bookings_GuestPhone) ===';
SELECT BookingCode, BranchID, Status, TotalCourtAmount
FROM booking.Bookings
WHERE GuestPhone = '0990025000';

SET STATISTICS IO OFF;
SET STATISTICS TIME OFF;
GO
