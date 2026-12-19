-- ============================================================================
-- ShuttleSlot DB - 06_triggers.sql
-- 6 Multi-Row Set-Based Triggers (properly handling inserted & deleted)
-- ============================================================================
USE [ShuttleSlotDB];
GO

SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
GO

-- ============================================================================
-- Trigger 1: POS Consumables Stock Deduction, Oversell Block & Invoice PosSubtotal Sync
-- ============================================================================
CREATE OR ALTER TRIGGER pos.trg_InvoiceProductItems_AfterChange
ON pos.InvoiceProductItems
AFTER INSERT, UPDATE, DELETE
AS
BEGIN
    SET NOCOUNT ON;

    -- Net stock delta per ProductID (+delta means deduct from stock, -delta means return to stock)
    ;WITH Delta AS (
        SELECT ProductID, SUM(QtyChange) AS NetQtyDeducted
        FROM (
            SELECT ProductID, Quantity AS QtyChange FROM inserted
            UNION ALL
            SELECT ProductID, -Quantity AS QtyChange FROM deleted
        ) AS x
        GROUP BY ProductID
    )
    SELECT p.ProductID
    INTO #InsufficientStock
    FROM pos.Products AS p
    INNER JOIN Delta AS d ON d.ProductID = p.ProductID
    WHERE p.StockQuantity < d.NetQtyDeducted;

    IF EXISTS (SELECT 1 FROM #InsufficientStock)
    BEGIN
        DROP TABLE #InsufficientStock;
        IF @@TRANCOUNT > 0 ROLLBACK TRAN;
        THROW 50010, 'INSUFFICIENT_STOCK', 1;
    END;
    DROP TABLE #InsufficientStock;

    ;WITH Delta AS (
        SELECT ProductID, SUM(QtyChange) AS NetQtyDeducted
        FROM (
            SELECT ProductID, Quantity AS QtyChange FROM inserted
            UNION ALL
            SELECT ProductID, -Quantity AS QtyChange FROM deleted
        ) AS x
        GROUP BY ProductID
    )
    UPDATE p
    SET p.StockQuantity = p.StockQuantity - d.NetQtyDeducted
    FROM pos.Products AS p
    INNER JOIN Delta AS d ON d.ProductID = p.ProductID;

    -- Recalculate PosSubtotal for affected invoices
    ;WITH AffectedInvoices AS (
        SELECT InvoiceID FROM inserted
        UNION
        SELECT InvoiceID FROM deleted
    )
    UPDATE inv
    SET inv.PosSubtotal = ISNULL((
            SELECT SUM(pi.LineTotal)
            FROM pos.InvoiceProductItems AS pi
            WHERE pi.InvoiceID = inv.InvoiceID
        ), 0),
        inv.UpdatedAt = SYSDATETIME()
    FROM booking.Invoices AS inv
    INNER JOIN AffectedInvoices AS a ON a.InvoiceID = inv.InvoiceID;
END;
GO

-- ============================================================================
-- Trigger 2: Equipment Rentals Stock Sync & Invoice RentalSubtotal Sync
-- ============================================================================
CREATE OR ALTER TRIGGER pos.trg_EquipmentRentals_AfterChange
ON pos.EquipmentRentals
AFTER INSERT, UPDATE, DELETE
AS
BEGIN
    SET NOCOUNT ON;

    -- Active rented quantity change per ProductID
    ;WITH RentedDelta AS (
        SELECT ProductID, SUM(QtyChange) AS NetRented
        FROM (
            SELECT ProductID, CASE WHEN RentalStatus = 'Rented' THEN Quantity ELSE 0 END AS QtyChange FROM inserted
            UNION ALL
            SELECT ProductID, CASE WHEN RentalStatus = 'Rented' THEN -Quantity ELSE 0 END AS QtyChange FROM deleted
        ) AS x
        GROUP BY ProductID
    )
    SELECT p.ProductID
    INTO #InsufficientRentalStock
    FROM pos.Products AS p
    INNER JOIN RentedDelta AS d ON d.ProductID = p.ProductID
    WHERE p.StockQuantity < d.NetRented;

    IF EXISTS (SELECT 1 FROM #InsufficientRentalStock)
    BEGIN
        DROP TABLE #InsufficientRentalStock;
        IF @@TRANCOUNT > 0 ROLLBACK TRAN;
        THROW 50010, 'INSUFFICIENT_STOCK', 1;
    END;
    DROP TABLE #InsufficientRentalStock;

    ;WITH RentedDelta AS (
        SELECT ProductID, SUM(QtyChange) AS NetRented
        FROM (
            SELECT ProductID, CASE WHEN RentalStatus = 'Rented' THEN Quantity ELSE 0 END AS QtyChange FROM inserted
            UNION ALL
            SELECT ProductID, CASE WHEN RentalStatus = 'Rented' THEN -Quantity ELSE 0 END AS QtyChange FROM deleted
        ) AS x
        GROUP BY ProductID
    )
    UPDATE p
    SET p.StockQuantity = p.StockQuantity - d.NetRented
    FROM pos.Products AS p
    INNER JOIN RentedDelta AS d ON d.ProductID = p.ProductID;

    -- Recalculate RentalSubtotal for affected invoices
    ;WITH AffectedInvoices AS (
        SELECT InvoiceID FROM inserted
        UNION
        SELECT InvoiceID FROM deleted
    )
    UPDATE inv
    SET inv.RentalSubtotal = ISNULL((
            SELECT SUM(er.TotalRentalFee)
            FROM pos.EquipmentRentals AS er
            WHERE er.InvoiceID = inv.InvoiceID
        ), 0),
        inv.UpdatedAt = SYSDATETIME()
    FROM booking.Invoices AS inv
    INNER JOIN AffectedInvoices AS a ON a.InvoiceID = inv.InvoiceID;
END;
GO

-- ============================================================================
-- Trigger 3: Sync Bookings.TotalCourtAmount & Invoices.CourtSubtotal from BookingSlots
-- ============================================================================
CREATE OR ALTER TRIGGER booking.trg_BookingSlots_SyncCourtAmount
ON booking.BookingSlots
AFTER INSERT, UPDATE, DELETE
AS
BEGIN
    SET NOCOUNT ON;

    ;WITH AffectedBookings AS (
        SELECT BookingID FROM inserted
        UNION
        SELECT BookingID FROM deleted
    ),
    BookingSums AS (
        SELECT
            a.BookingID,
            ISNULL(SUM(CASE WHEN bs.SlotStatus IN ('Held', 'Booked') THEN bs.UnitPrice ELSE 0 END), 0) AS NewTotal
        FROM AffectedBookings AS a
        LEFT JOIN booking.BookingSlots AS bs ON bs.BookingID = a.BookingID
        GROUP BY a.BookingID
    )
    UPDATE b
    SET b.TotalCourtAmount = s.NewTotal,
        b.UpdatedAt = SYSDATETIME()
    FROM booking.Bookings AS b
    INNER JOIN BookingSums AS s ON s.BookingID = b.BookingID;

    ;WITH AffectedBookings AS (
        SELECT BookingID FROM inserted
        UNION
        SELECT BookingID FROM deleted
    )
    UPDATE inv
    SET inv.CourtSubtotal = b.TotalCourtAmount,
        inv.UpdatedAt = SYSDATETIME()
    FROM booking.Invoices AS inv
    INNER JOIN booking.Bookings AS b ON b.BookingID = inv.BookingID
    INNER JOIN AffectedBookings AS a ON a.BookingID = inv.BookingID;
END;
GO

-- ============================================================================
-- Trigger 4: Sync PaidAmount, PaymentStatus, LoyaltyPoints & Auto Tier Upgrade
-- ============================================================================
CREATE OR ALTER TRIGGER booking.trg_Payments_UpdateLoyaltyAndTier
ON booking.Payments
AFTER INSERT
AS
BEGIN
    SET NOCOUNT ON;

    -- Only process completed Payment transactions
    IF NOT EXISTS (SELECT 1 FROM inserted WHERE TransactionType = 'Payment' AND Status = 'Completed')
        RETURN;

    -- 1. Update Invoices PaidAmount & PaymentStatus
    ;WITH PaySums AS (
        SELECT InvoiceID, SUM(Amount) AS AddedPaid
        FROM inserted
        WHERE TransactionType = 'Payment' AND Status = 'Completed'
        GROUP BY InvoiceID
    )
    UPDATE inv
    SET inv.PaidAmount = inv.PaidAmount + ps.AddedPaid,
        inv.PaymentStatus = CASE
            WHEN (inv.PaidAmount + ps.AddedPaid) >= inv.FinalAmount THEN 'Paid'
            WHEN (inv.PaidAmount + ps.AddedPaid) > 0 THEN 'PartiallyPaid'
            ELSE 'Unpaid'
        END,
        inv.UpdatedAt = SYSDATETIME()
    FROM booking.Invoices AS inv
    INNER JOIN PaySums AS ps ON ps.InvoiceID = inv.InvoiceID;

    -- 2. Add TotalSpent & LoyaltyPoints (1 point per 10,000 VND) and auto-upgrade Tier
    DECLARE @CustomerSpend TABLE (
        CustomerID INT PRIMARY KEY,
        AddedSpend DECIMAL(14,0) NOT NULL,
        OldTierID  INT NOT NULL
    );

    INSERT INTO @CustomerSpend (CustomerID, AddedSpend, OldTierID)
    SELECT
        b.CustomerID,
        SUM(ins.Amount) AS AddedSpend,
        cu.TierID
    FROM inserted AS ins
    INNER JOIN booking.Invoices AS inv ON inv.InvoiceID = ins.InvoiceID
    INNER JOIN booking.Bookings AS b ON b.BookingID = inv.BookingID
    INNER JOIN customer.Customers AS cu ON cu.CustomerID = b.CustomerID
    WHERE ins.TransactionType = 'Payment'
      AND ins.Status = 'Completed'
      AND b.CustomerID IS NOT NULL
    GROUP BY b.CustomerID, cu.TierID;

    IF EXISTS (SELECT 1 FROM @CustomerSpend)
    BEGIN
        UPDATE cu
        SET cu.TotalSpent    = cu.TotalSpent + cs.AddedSpend,
            cu.LoyaltyPoints = cu.LoyaltyPoints + CAST(FLOOR(cs.AddedSpend / 10000.0) AS INT)
        FROM customer.Customers AS cu
        INNER JOIN @CustomerSpend AS cs ON cs.CustomerID = cu.CustomerID;

        -- Compute highest eligible TierID
        UPDATE cu
        SET cu.TierID = bestTier.TierID
        FROM customer.Customers AS cu
        INNER JOIN @CustomerSpend AS cs ON cs.CustomerID = cu.CustomerID
        CROSS APPLY (
            SELECT TOP (1) mt.TierID
            FROM customer.MembershipTiers AS mt
            WHERE mt.MinTotalSpent <= cu.TotalSpent
            ORDER BY mt.MinTotalSpent DESC
        ) AS bestTier
        WHERE bestTier.TierID > cu.TierID;

        -- Send Notification for upgraded customers
        INSERT INTO customer.Notifications (CustomerID, Title, Message, NotificationType)
        SELECT
            cu.CustomerID,
            N'Chúc mừng thăng hạng thành viên ' + mt.TierName + N'!',
            N'Bạn vừa được nâng lên hạng ' + mt.TierName + N' với ưu đãi giảm ' + CAST(CAST(mt.DiscountPercent AS INT) AS NVARCHAR(5)) + N'% tiền sân.',
            'TierUpgraded'
        FROM customer.Customers AS cu
        INNER JOIN @CustomerSpend AS cs ON cs.CustomerID = cu.CustomerID
        INNER JOIN customer.MembershipTiers AS mt ON mt.TierID = cu.TierID
        WHERE cu.TierID > cs.OldTierID;
    END;
END;
GO

-- ============================================================================
-- Trigger 5: Audit PricingRules Changes (PII-Free AuditLog)
-- ============================================================================
CREATE OR ALTER TRIGGER org.trg_PricingRules_Audit
ON org.PricingRules
AFTER UPDATE
AS
BEGIN
    SET NOCOUNT ON;

    INSERT INTO audit.AuditLogs (TableName, RecordID, ActionType, OldValues, NewValues, ChangedByActor)
    SELECT
        'org.PricingRules',
        CAST(i.PricingRuleID AS VARCHAR(50)),
        'PRICE_CHANGE',
        N'{"PricePerSlot":' + CAST(d.PricePerSlot AS NVARCHAR(20)) + N',"IsActive":' + CAST(d.IsActive AS NVARCHAR(5)) + N'}',
        N'{"PricePerSlot":' + CAST(i.PricePerSlot AS NVARCHAR(20)) + N',"IsActive":' + CAST(i.IsActive AS NVARCHAR(5)) + N'}',
        SYSTEM_USER
    FROM inserted AS i
    INNER JOIN deleted AS d ON d.PricingRuleID = i.PricingRuleID
    WHERE i.PricePerSlot <> d.PricePerSlot OR i.IsActive <> d.IsActive;
END;
GO

-- ============================================================================
-- Trigger 6: Prevent Hard Delete of Courts That Have Bookings (INSTEAD OF DELETE)
-- ============================================================================
CREATE OR ALTER TRIGGER org.trg_Courts_PreventHardDelete
ON org.Courts
INSTEAD OF DELETE
AS
BEGIN
    SET NOCOUNT ON;

    IF EXISTS (
        SELECT 1
        FROM deleted AS d
        INNER JOIN booking.BookingSlots AS bs ON bs.CourtID = d.CourtID
    )
    BEGIN
        THROW 50011, 'CANNOT_HARD_DELETE_COURT_WITH_BOOKINGS', 1;
    END;

    DELETE c
    FROM org.Courts AS c
    INNER JOIN deleted AS d ON d.CourtID = c.CourtID;
END;
GO
