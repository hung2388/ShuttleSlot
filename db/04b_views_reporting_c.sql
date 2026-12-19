-- ============================================================================
-- ShuttleSlot DB - 04b_views_reporting_c.sql
-- [OWNED BY MEMBER C] - 3 Read-Only Reporting Views
-- Run after 04_views.sql. Do NOT modify any core tables.
-- ============================================================================
USE [ShuttleSlotDB];
GO

SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
GO

-- View 1: Branch Court Catalog with aggregated Amenities (STRING_AGG)
CREATE OR ALTER VIEW analytics.vw_BranchCourtCatalog
AS
SELECT
    b.BranchID,
    b.BranchCode,
    b.BranchName,
    b.City,
    c.CourtID,
    c.CourtCode,
    c.CourtName,
    c.CourtType,
    c.SurfaceType,
    c.Zone,
    c.HasAC,
    STRING_AGG(a.AmenityName, N', ') WITHIN GROUP (ORDER BY a.AmenityName) AS AmenitiesList
FROM org.Courts AS c
INNER JOIN org.Branches AS b ON b.BranchID = c.BranchID
LEFT JOIN org.CourtAmenities AS ca ON ca.CourtID = c.CourtID
LEFT JOIN org.Amenities AS a ON a.AmenityID = ca.AmenityID
WHERE c.IsDeleted = 0 AND c.Status = 'Active'
GROUP BY b.BranchID, b.BranchCode, b.BranchName, b.City,
         c.CourtID, c.CourtCode, c.CourtName, c.CourtType, c.SurfaceType, c.Zone, c.HasAC;
GO

-- View 2: Customer Booking History Summary
CREATE OR ALTER VIEW analytics.vw_CustomerBookingHistory
AS
SELECT
    cu.CustomerID,
    cu.FullName,
    mt.TierName,
    b.BookingID,
    b.BookingCode,
    br.BranchName,
    b.Status AS BookingStatus,
    b.PaymentTerm,
    i.FinalAmount,
    i.PaymentStatus,
    b.CreatedAt
FROM customer.Customers AS cu
INNER JOIN customer.MembershipTiers AS mt ON mt.TierID = cu.TierID
INNER JOIN booking.Bookings AS b ON b.CustomerID = cu.CustomerID
INNER JOIN org.Branches AS br ON br.BranchID = b.BranchID
LEFT JOIN booking.Invoices AS i ON i.BookingID = b.BookingID
WHERE cu.IsDeleted = 0;
GO

-- View 3: Low Stock Alert for POS Inventory
CREATE OR ALTER VIEW analytics.vw_LowStockAlert
AS
SELECT
    p.ProductID,
    b.BranchCode,
    b.BranchName,
    p.SKU,
    p.ProductName,
    p.Category,
    p.ItemKind,
    p.StockQuantity,
    p.ReorderLevel,
    (p.ReorderLevel - p.StockQuantity) AS ShortageQty
FROM pos.Products AS p
INNER JOIN org.Branches AS b ON b.BranchID = p.BranchID
WHERE p.IsDeleted = 0
  AND p.IsActive = 1
  AND p.StockQuantity <= p.ReorderLevel;
GO
