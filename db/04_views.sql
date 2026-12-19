-- ============================================================================
-- ShuttleSlot DB - 04_views.sql
-- Core Views + Indexed View (WITH SCHEMABINDING + UNIQUE CLUSTERED INDEX)
-- ============================================================================
USE [ShuttleSlotDB];
GO

SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
GO

-- ============================================================================
-- 1. INDEXED VIEW (WITH SCHEMABINDING + COUNT_BIG + UNIQUE CLUSTERED INDEX)
-- Query on Express Edition with: SELECT ... FROM analytics.vw_BranchDailyRevenue_Indexed WITH (NOEXPAND)
-- ============================================================================
CREATE VIEW analytics.vw_BranchDailyRevenue_Indexed
WITH SCHEMABINDING
AS
SELECT
    i.BranchID,
    i.InvoiceDate,
    COUNT_BIG(*)        AS PaidInvoiceCount,
    SUM(i.CourtSubtotal)  AS TotalCourtRevenue,
    SUM(i.PosSubtotal)    AS TotalPosRevenue,
    SUM(i.RentalSubtotal) AS TotalRentalRevenue,
    SUM(i.FinalAmount)    AS TotalNetRevenue
FROM booking.Invoices AS i
WHERE i.PaymentStatus = 'Paid'
GROUP BY i.BranchID, i.InvoiceDate;
GO

CREATE UNIQUE CLUSTERED INDEX CIX_vw_BranchDailyRevenue
    ON analytics.vw_BranchDailyRevenue_Indexed (BranchID, InvoiceDate);
GO

-- ============================================================================
-- 2. Unified Cashflow View (Demonstrates UNION ALL across 3 revenue streams)
-- ============================================================================
CREATE OR ALTER VIEW analytics.vw_UnifiedCashflow
AS
SELECT
    b.BranchID,
    bs.PlayDate AS RevenueDate,
    'Court'     AS RevenueStream,
    bs.UnitPrice AS Amount
FROM booking.BookingSlots AS bs
INNER JOIN booking.Bookings AS b ON b.BookingID = bs.BookingID
WHERE bs.SlotStatus = 'Booked'
  AND b.Status IN ('Confirmed', 'CheckedIn', 'Completed')

UNION ALL

SELECT
    i.BranchID,
    CAST(pi.AddedAt AS DATE) AS RevenueDate,
    'POS'                    AS RevenueStream,
    pi.LineTotal             AS Amount
FROM pos.InvoiceProductItems AS pi
INNER JOIN booking.Invoices AS i ON i.InvoiceID = pi.InvoiceID
WHERE i.PaymentStatus <> 'Refunded'

UNION ALL

SELECT
    i.BranchID,
    CAST(er.RentedAt AS DATE) AS RevenueDate,
    'Rental'                  AS RevenueStream,
    er.TotalRentalFee         AS Amount
FROM pos.EquipmentRentals AS er
INNER JOIN booking.Invoices AS i ON i.InvoiceID = er.InvoiceID
WHERE i.PaymentStatus <> 'Refunded';
GO

-- ============================================================================
-- 3. Daily Court Schedule View
-- ============================================================================
CREATE OR ALTER VIEW analytics.vw_DailyCourtSchedule
AS
SELECT
    b.BranchID,
    br.BranchCode,
    br.BranchName,
    bs.PlayDate,
    c.CourtID,
    c.CourtCode,
    c.CourtName,
    c.CourtType,
    ts.SlotID,
    ts.StartTime,
    ts.EndTime,
    ts.TimeBand,
    bs.BookingSlotID,
    bs.BookingID,
    b.BookingCode,
    b.Status AS BookingStatus,
    bs.SlotStatus,
    bs.UnitPrice,
    b.PaymentTerm,
    b.NeedsReassignment
FROM booking.BookingSlots AS bs
INNER JOIN booking.Bookings AS b ON b.BookingID = bs.BookingID
INNER JOIN org.Courts AS c ON c.CourtID = bs.CourtID
INNER JOIN org.Branches AS br ON br.BranchID = b.BranchID
INNER JOIN org.TimeSlots AS ts ON ts.SlotID = bs.SlotID;
GO

-- ============================================================================
-- 4. Peak Hour Utilization Stats View
-- ============================================================================
CREATE OR ALTER VIEW analytics.vw_PeakHourStats
AS
SELECT
    b.BranchID,
    br.BranchName,
    ts.SlotID,
    ts.StartTime,
    ts.EndTime,
    ts.TimeBand,
    COUNT(bs.BookingSlotID) AS TotalBookedSlots,
    SUM(bs.UnitPrice)       AS GrossSlotRevenue
FROM booking.BookingSlots AS bs
INNER JOIN booking.Bookings AS b ON b.BookingID = bs.BookingID
INNER JOIN org.Branches AS br ON br.BranchID = b.BranchID
INNER JOIN org.TimeSlots AS ts ON ts.SlotID = bs.SlotID
WHERE bs.SlotStatus = 'Booked'
  AND b.Status IN ('Confirmed', 'CheckedIn', 'Completed')
GROUP BY b.BranchID, br.BranchName, ts.SlotID, ts.StartTime, ts.EndTime, ts.TimeBand;
GO

-- ============================================================================
-- 5. Branch Ratings View (Used on Leaflet Map Markers)
-- ============================================================================
CREATE OR ALTER VIEW analytics.vw_BranchRatings
AS
SELECT
    br.BranchID,
    br.BranchCode,
    br.BranchName,
    COUNT(r.ReviewID) AS ReviewCount,
    CAST(ISNULL(AVG(CAST(r.Rating AS DECIMAL(4,2))), 0) AS DECIMAL(3,2)) AS AvgRating
FROM org.Branches AS br
LEFT JOIN customer.Reviews AS r ON r.BranchID = br.BranchID
WHERE br.IsDeleted = 0
GROUP BY br.BranchID, br.BranchCode, br.BranchName;
GO
