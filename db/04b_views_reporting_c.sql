-- ============================================================================
-- ShuttleSlot DB - 04b_views_reporting_c.sql
-- [OWNED BY MEMBER C] - 5 Read-Only Reporting Views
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
    b.BranchID,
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
    b.BranchID,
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

-- View 4: Top Selling POS Products (realized revenue: Paid invoices & non-cancelled/expired bookings only)
CREATE OR ALTER VIEW analytics.vw_TopSellingProducts
AS
SELECT
    p.ProductID,
    b.BranchID,
    b.BranchCode,
    b.BranchName,
    p.SKU,
    p.ProductName,
    p.Category,
    p.ItemKind,
    p.UnitPrice                                                    AS CurrentUnitPrice,
    p.StockQuantity,
    COUNT(s.InvoiceItemID)                                         AS SaleCount,
    COUNT(DISTINCT s.InvoiceID)                                    AS InvoiceCount,
    ISNULL(SUM(s.Quantity), 0)                                     AS TotalQuantitySold,
    CAST(COALESCE(SUM(s.LineTotal), 0) AS DECIMAL(14,0))           AS TotalRevenue,
    CAST(
        COALESCE(SUM(s.LineTotal), 0) / NULLIF(SUM(s.Quantity), 0)
        AS DECIMAL(12,0)
    )                                                              AS AvgUnitPrice
FROM pos.Products AS p
INNER JOIN org.Branches AS b ON b.BranchID = p.BranchID
LEFT JOIN (
    SELECT
        pi.InvoiceItemID,
        pi.InvoiceID,
        pi.ProductID,
        pi.Quantity,
        pi.LineTotal
    FROM pos.InvoiceProductItems AS pi
    INNER JOIN booking.Invoices AS i
        ON i.InvoiceID = pi.InvoiceID
       AND i.PaymentStatus = 'Paid'
    INNER JOIN booking.Bookings AS bk
        ON bk.BookingID = i.BookingID
       AND bk.Status NOT IN ('Cancelled', 'Expired')
) AS s ON s.ProductID = p.ProductID
WHERE p.IsDeleted = 0
  AND b.IsDeleted = 0
GROUP BY
    p.ProductID,
    b.BranchID,
    b.BranchCode,
    b.BranchName,
    p.SKU,
    p.ProductName,
    p.Category,
    p.ItemKind,
    p.UnitPrice,
    p.StockQuantity
HAVING ISNULL(SUM(s.Quantity), 0) > 0;
GO

-- View 5: Voucher Effectiveness (realized usage on Paid, non-cancelled/expired bookings;
-- LEFT JOIN keeps unused vouchers with 0; RecordedUsedCount retains raw Vouchers.UsedCount for audit)
CREATE OR ALTER VIEW analytics.vw_VoucherEffectiveness
AS
SELECT
    v.VoucherID,
    v.VoucherCode,
    v.Description,
    v.DiscountType,
    v.DiscountValue,
    v.MaxDiscountAmount,
    v.MinOrderAmount,
    v.ValidFrom,
    v.ValidTo,
    v.IsActive,
    v.MaxUsage,
    v.UsedCount                                                    AS RecordedUsedCount,
    COUNT(vu.VoucherUsageID)                                       AS ActualUsageCount,
    CAST(
        ISNULL(
            COUNT(vu.VoucherUsageID) * 100.0 / NULLIF(v.MaxUsage, 0),
            0.00
        ) AS DECIMAL(6,2)
    )                                                              AS UsageRatePercent,
    CAST(COALESCE(SUM(vu.DiscountApplied), 0) AS DECIMAL(14,0))    AS TotalDiscountAmount,
    CAST(COALESCE(SUM(vu.FinalAmount), 0) AS DECIMAL(14,0))        AS TotalOrderRevenue
FROM booking.Vouchers AS v
LEFT JOIN (
    SELECT
        u.VoucherUsageID,
        u.VoucherID,
        u.DiscountApplied,
        i.FinalAmount
    FROM booking.VoucherUsages AS u
    INNER JOIN booking.Bookings AS bk
        ON bk.BookingID = u.BookingID
       AND bk.Status NOT IN ('Cancelled', 'Expired')
    INNER JOIN booking.Invoices AS i
        ON i.BookingID = bk.BookingID
       AND i.PaymentStatus = 'Paid'
) AS vu ON vu.VoucherID = v.VoucherID
GROUP BY
    v.VoucherID,
    v.VoucherCode,
    v.Description,
    v.DiscountType,
    v.DiscountValue,
    v.MaxDiscountAmount,
    v.MinOrderAmount,
    v.ValidFrom,
    v.ValidTo,
    v.IsActive,
    v.MaxUsage,
    v.UsedCount;
GO
