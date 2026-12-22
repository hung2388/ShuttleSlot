-- ============================================================================
-- ShuttleSlot DB - 10_queries_report_c.sql
-- [OWNED BY MEMBER C] - 10 Analytical SELECT Queries for Report & Defense Slides
-- Run after 04b_views_reporting_c.sql and 08a_core_seed.sql
-- ============================================================================
USE [ShuttleSlotDB];
GO

SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
GO

-- ============================================================================
-- Q1: [View: analytics.vw_BranchCourtCatalog]
-- Mục đích: Thống kê cơ cấu sân đang hoạt động theo chi nhánh & loại sân
-- Kỹ thuật: Truy vấn View, GROUP BY, SUM(CASE ...), COUNT
-- ============================================================================
SELECT
    BranchCode,
    BranchName,
    City,
    CourtType,
    COUNT(*)                                        AS ActiveCourts,
    SUM(CASE WHEN HasAC = 1 THEN 1 ELSE 0 END)      AS CourtsWithAC,
    SUM(CASE WHEN SurfaceType = 'PVC' THEN 1 ELSE 0 END) AS PvcCourts
FROM analytics.vw_BranchCourtCatalog
GROUP BY BranchCode, BranchName, City, CourtType
ORDER BY BranchCode, CourtType;
GO

-- ============================================================================
-- Q2: [View: analytics.vw_CustomerBookingHistory]
-- Mục đích: Tổng hợp lịch sử đặt sân & giá trị chi tiêu của khách hàng đã thanh toán
-- Kỹ thuật: Truy vấn View, GROUP BY, HAVING, COUNT, SUM, AVG, ISNULL
-- ============================================================================
SELECT
    CustomerID,
    FullName,
    TierName,
    COUNT(DISTINCT BookingID)                                    AS TotalBookings,
    SUM(CASE WHEN PaymentStatus = 'Paid' THEN 1 ELSE 0 END)      AS PaidBookings,
    CAST(ISNULL(SUM(CASE WHEN PaymentStatus = 'Paid' THEN FinalAmount ELSE 0 END), 0) AS DECIMAL(14,0)) AS TotalPaidAmount,
    CAST(ISNULL(AVG(CASE WHEN PaymentStatus = 'Paid' THEN FinalAmount END), 0) AS DECIMAL(14,0))        AS AvgPaidOrderAmount
FROM analytics.vw_CustomerBookingHistory
WHERE BookingStatus NOT IN ('Cancelled', 'Expired')
GROUP BY CustomerID, FullName, TierName
HAVING SUM(CASE WHEN PaymentStatus = 'Paid' THEN 1 ELSE 0 END) >= 1
ORDER BY TotalPaidAmount DESC, CustomerID ASC;
GO

-- ============================================================================
-- Q3: [View: analytics.vw_LowStockAlert + JOIN pos.Products]
-- Mục đích: Cảnh báo tồn kho POS thấp kèm mức độ ưu tiên & ước tính chi phí nhập bù
-- Kỹ thuật: View + JOIN bảng gốc, CASE phân mức cảnh báo, phép tính tồn kho
-- ============================================================================
SELECT
    v.BranchCode,
    v.BranchName,
    v.SKU,
    v.ProductName,
    v.Category,
    v.ItemKind,
    v.StockQuantity,
    v.ReorderLevel,
    v.ShortageQty,
    CAST(v.ShortageQty * p.UnitPrice AS DECIMAL(14,0)) AS EstimatedRestockValue,
    CASE
        WHEN v.StockQuantity = 0 THEN N'Khẩn cấp (Hết hàng)'
        WHEN v.StockQuantity <= v.ReorderLevel * 0.5 THEN N'Cao (Còn <= 50% ngưỡng)'
        ELSE N'Trung bình (Cần nhập sớm)'
    END AS AlertPriority
FROM analytics.vw_LowStockAlert AS v
INNER JOIN pos.Products AS p ON p.ProductID = v.ProductID
ORDER BY v.StockQuantity ASC, v.ShortageQty DESC;
GO

-- ============================================================================
-- Q4: [View: analytics.vw_TopSellingProducts + Window Functions]
-- Mục đích: Xếp hạng sản phẩm POS bán chạy theo từng chi nhánh & tỷ trọng doanh thu
-- Kỹ thuật: ROW_NUMBER(), RANK(), DENSE_RANK(), SUM() OVER(...) tính tỷ trọng %
-- ============================================================================
SELECT
    BranchCode,
    SKU,
    ProductName,
    Category,
    SaleCount,
    TotalQuantitySold,
    TotalRevenue,
    ROW_NUMBER() OVER (PARTITION BY BranchID ORDER BY TotalRevenue DESC, TotalQuantitySold DESC) AS RowNumInBranch,
    RANK()       OVER (ORDER BY TotalRevenue DESC)                                               AS GlobalRevenueRank,
    DENSE_RANK() OVER (ORDER BY TotalQuantitySold DESC)                                          AS GlobalQtyDenseRank,
    CAST(
        TotalRevenue * 100.0 / NULLIF(SUM(TotalRevenue) OVER (), 0)
        AS DECIMAL(6,2)
    ) AS ShareOfTotalPosPct,
    CAST(
        TotalRevenue * 100.0 / NULLIF(SUM(TotalRevenue) OVER (PARTITION BY BranchID), 0)
        AS DECIMAL(6,2)
    ) AS ShareOfBranchPosPct
FROM analytics.vw_TopSellingProducts
ORDER BY BranchCode, RowNumInBranch;
GO

-- ============================================================================
-- Q5: [View: analytics.vw_VoucherEffectiveness]
-- Mục đích: Đánh giá hiệu quả khuyến mãi của toàn bộ Voucher (kể cả chưa dùng)
-- Kỹ thuật: View (LEFT JOIN + NULLIF), CASE trạng thái hiệu lực, tính tỷ lệ giảm giá
-- ============================================================================
SELECT
    VoucherCode,
    DiscountType,
    DiscountValue,
    ActualUsageCount,
    MaxUsage,
    UsageRatePercent,
    TotalDiscountAmount,
    TotalOrderRevenue,
    CAST(
        TotalDiscountAmount * 100.0 / NULLIF(TotalOrderRevenue + TotalDiscountAmount, 0)
        AS DECIMAL(6,2)
    ) AS EffectiveDiscountPct,
    CASE
        WHEN IsActive = 0 THEN N'Đang tắt'
        WHEN SYSDATETIME() > ValidTo THEN N'Hết hạn'
        WHEN SYSDATETIME() < ValidFrom THEN N'Chưa bắt đầu'
        WHEN ActualUsageCount >= MaxUsage THEN N'Đã hết lượt'
        ELSE N'Đang hiệu lực'
    END AS VoucherStatus
FROM analytics.vw_VoucherEffectiveness
ORDER BY ActualUsageCount DESC, TotalDiscountAmount DESC, VoucherCode ASC;
GO

-- ============================================================================
-- Q6: [Cross-Schema JOIN: org + customer + booking + pos + GROUP BY/HAVING]
-- Mục đích: Phân tích doanh thu kết hợp (Sân + POS + Thuê vợt) theo chi nhánh & hạng khách
-- Kỹ thuật: JOIN 4 schema, GROUP BY, HAVING lọc nhóm doanh thu ròng >= 200.000đ
-- ============================================================================
SELECT
    br.BranchCode,
    br.BranchName,
    ISNULL(mt.TierName, 'WalkInGuest') AS CustomerSegment,
    COUNT(DISTINCT b.BookingID)        AS BookingCount,
    CAST(SUM(i.CourtSubtotal)  AS DECIMAL(14,0)) AS CourtRevenue,
    CAST(SUM(i.PosSubtotal)    AS DECIMAL(14,0)) AS PosRevenue,
    CAST(SUM(i.RentalSubtotal) AS DECIMAL(14,0)) AS RentalRevenue,
    CAST(SUM(i.TotalDiscount)  AS DECIMAL(14,0)) AS TotalDiscount,
    CAST(SUM(i.FinalAmount)    AS DECIMAL(14,0)) AS NetRevenue
FROM booking.Bookings AS b
INNER JOIN org.Branches AS br ON br.BranchID = b.BranchID
INNER JOIN booking.Invoices AS i ON i.BookingID = b.BookingID
LEFT JOIN customer.Customers AS cu ON cu.CustomerID = b.CustomerID
LEFT JOIN customer.MembershipTiers AS mt ON mt.TierID = cu.TierID
LEFT JOIN (
    SELECT DISTINCT InvoiceID
    FROM pos.InvoiceProductItems
) AS posInv ON posInv.InvoiceID = i.InvoiceID
WHERE b.Status NOT IN ('Cancelled', 'Expired')
  AND i.PaymentStatus = 'Paid'
GROUP BY br.BranchCode, br.BranchName, ISNULL(mt.TierName, 'WalkInGuest')
HAVING SUM(i.FinalAmount) >= 200000
ORDER BY br.BranchCode, NetRevenue DESC;
GO

-- ============================================================================
-- Q7: [Indexed View WITH (NOEXPAND) + Running Total Window Function]
-- Mục đích: Chuỗi doanh thu theo ngày & doanh thu lũy kế (Running Total) từng chi nhánh
-- Kỹ thuật: Indexed View hint WITH (NOEXPAND), SUM() OVER (ORDER BY ... ROWS UNBOUNDED PRECEDING)
-- ============================================================================
SELECT
    br.BranchCode,
    br.BranchName,
    v.InvoiceDate,
    v.PaidInvoiceCount,
    v.TotalCourtRevenue,
    v.TotalPosRevenue,
    v.TotalRentalRevenue,
    v.TotalNetRevenue,
    SUM(v.TotalNetRevenue) OVER (
        PARTITION BY v.BranchID
        ORDER BY v.InvoiceDate
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS CumulativeBranchRevenue,
    CAST(
        AVG(v.TotalNetRevenue) OVER (
            PARTITION BY v.BranchID
            ORDER BY v.InvoiceDate
            ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
        ) AS DECIMAL(14,0)
    ) AS MovingAvg3Records
FROM analytics.vw_BranchDailyRevenue_Indexed AS v WITH (NOEXPAND)
INNER JOIN org.Branches AS br ON br.BranchID = v.BranchID
ORDER BY br.BranchCode, v.InvoiceDate ASC;
GO

-- ============================================================================
-- Q8: [Descriptive Statistics: Mean, Median, Variance, StdDev]
-- Mục đích: Thống kê mô tả giá trị hóa đơn đã thanh toán theo từng chi nhánh
-- Kỹ thuật: AVG(), PERCENTILE_CONT(0.5) WITHIN GROUP (...) OVER (...), VAR(), STDEV()
-- ============================================================================
;WITH PaidInvoices AS (
    SELECT
        i.InvoiceID,
        i.BranchID,
        br.BranchCode,
        br.BranchName,
        i.FinalAmount
    FROM booking.Invoices AS i
    INNER JOIN org.Branches AS br ON br.BranchID = i.BranchID
    WHERE i.PaymentStatus = 'Paid'
),
BranchAgg AS (
    SELECT
        BranchID,
        BranchCode,
        BranchName,
        COUNT(*) AS PaidInvoiceCount,
        CAST(AVG(FinalAmount) AS DECIMAL(14,0)) AS MeanInvoiceAmount,
        CAST(ISNULL(VAR(CAST(FinalAmount AS FLOAT)), 0) AS DECIMAL(18,2))   AS VarianceAmount,
        CAST(ISNULL(STDEV(CAST(FinalAmount AS FLOAT)), 0) AS DECIMAL(14,2)) AS StdDevAmount,
        CAST(MIN(FinalAmount) AS DECIMAL(14,0)) AS MinInvoiceAmount,
        CAST(MAX(FinalAmount) AS DECIMAL(14,0)) AS MaxInvoiceAmount
    FROM PaidInvoices
    GROUP BY BranchID, BranchCode, BranchName
),
BranchMedian AS (
    SELECT DISTINCT
        BranchID,
        CAST(
            PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY FinalAmount)
            OVER (PARTITION BY BranchID)
            AS DECIMAL(14,0)
        ) AS MedianInvoiceAmount
    FROM PaidInvoices
)
SELECT
    a.BranchCode,
    a.BranchName,
    a.PaidInvoiceCount,
    a.MeanInvoiceAmount,
    m.MedianInvoiceAmount,
    a.VarianceAmount,
    a.StdDevAmount,
    a.MinInvoiceAmount,
    a.MaxInvoiceAmount
FROM BranchAgg AS a
INNER JOIN BranchMedian AS m ON m.BranchID = a.BranchID
ORDER BY a.BranchCode;
GO

-- ============================================================================
-- Q9: [Set Operation: EXCEPT]
-- Mục đích: Tìm khách hàng đã từng đặt sân hợp lệ NHƯNG chưa từng mua đồ POS (cơ hội bán chéo)
-- Kỹ thuật: EXCEPT giữa 2 tập hợp liên schema (booking/customer vs pos/booking)
-- ============================================================================
;WITH BookedNotBoughtPos AS (
    SELECT b.CustomerID
    FROM booking.Bookings AS b
    WHERE b.CustomerID IS NOT NULL
      AND b.Status NOT IN ('Cancelled', 'Expired')

    EXCEPT

    SELECT b.CustomerID
    FROM pos.InvoiceProductItems AS pi
    INNER JOIN booking.Invoices AS i ON i.InvoiceID = pi.InvoiceID
    INNER JOIN booking.Bookings AS b ON b.BookingID = i.BookingID
    WHERE b.CustomerID IS NOT NULL
      AND b.Status NOT IN ('Cancelled', 'Expired')
      AND i.PaymentStatus <> 'Refunded'
)
SELECT
    cu.CustomerID,
    cu.FullName,
    mt.TierName,
    cu.TotalSpent,
    cu.LoyaltyPoints
FROM BookedNotBoughtPos AS x
INNER JOIN customer.Customers AS cu ON cu.CustomerID = x.CustomerID
INNER JOIN customer.MembershipTiers AS mt ON mt.TierID = cu.TierID
WHERE cu.IsDeleted = 0
ORDER BY cu.TotalSpent DESC;
GO

-- ============================================================================
-- Q10: [Set Operations: EXCEPT + INTERSECT + UNION ALL]
-- Mục đích: Phân loại tình trạng khai thác sân trong 30 ngày gần nhất (chưa có đơn vs vừa có đơn giờ vàng vừa có đánh giá)
-- Kỹ thuật: EXCEPT, INTERSECT, UNION ALL để tổng hợp báo cáo lấp đầy sân toàn hệ thống
-- ============================================================================
;WITH ActiveCourts AS (
    SELECT c.CourtID
    FROM org.Courts AS c
    WHERE c.IsDeleted = 0 AND c.Status = 'Active'
),
BookedLast30Days AS (
    SELECT DISTINCT bs.CourtID
    FROM booking.BookingSlots AS bs
    INNER JOIN booking.Bookings AS b ON b.BookingID = bs.BookingID
    WHERE bs.SlotStatus IN ('Held', 'Booked')
      AND b.Status NOT IN ('Cancelled', 'Expired')
      AND bs.PlayDate >= DATEADD(DAY, -30, CAST(SYSDATETIME() AS DATE))
),
PeakAndReviewedCourts AS (
    SELECT DISTINCT bs.CourtID
    FROM booking.BookingSlots AS bs
    INNER JOIN org.TimeSlots AS ts ON ts.SlotID = bs.SlotID
    WHERE bs.SlotStatus = 'Booked'
      AND ts.TimeBand = 'Peak'

    INTERSECT

    SELECT DISTINCT r.CourtID
    FROM customer.Reviews AS r
),
CourtSegments AS (
    SELECT CourtID, N'Chưa có đơn đặt (30 ngày)' AS CourtSegment
    FROM (
        SELECT CourtID FROM ActiveCourts
        EXCEPT
        SELECT CourtID FROM BookedLast30Days
    ) AS unbooked

    UNION ALL

    SELECT CourtID, N'Đặt giờ vàng & đã có đánh giá' AS CourtSegment
    FROM PeakAndReviewedCourts
)
SELECT
    cs.CourtSegment,
    br.BranchCode,
    c.CourtCode,
    c.CourtName,
    c.CourtType,
    c.SurfaceType
FROM CourtSegments AS cs
INNER JOIN org.Courts AS c ON c.CourtID = cs.CourtID
INNER JOIN org.Branches AS br ON br.BranchID = c.BranchID
ORDER BY cs.CourtSegment, br.BranchCode, c.CourtCode;
GO
