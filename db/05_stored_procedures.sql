-- ============================================================================
-- ShuttleSlot DB - 05_stored_procedures.sql
-- 11 Core Transactional & Analytics Stored Procedures
-- Error Code Map: 50001..50013 (See specs/04-api-architecture.md)
-- ============================================================================
USE [ShuttleSlotDB];
GO

SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
GO

-- ============================================================================
-- SP 1: Expire Unpaid PendingPayment Holds (called by FastAPI loop & on-demand)
-- ============================================================================
CREATE OR ALTER PROCEDURE booking.usp_ExpireUnpaidBookings
    @ReturnResult BIT = 0
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    DECLARE @ExpiredIds TABLE (BookingID INT PRIMARY KEY);

    BEGIN TRY
        BEGIN TRAN;

        UPDATE booking.Bookings
        SET Status = 'Expired',
            UpdatedAt = SYSDATETIME()
        OUTPUT inserted.BookingID INTO @ExpiredIds(BookingID)
        WHERE Status = 'PendingPayment'
          AND HoldExpiresAt IS NOT NULL
          AND HoldExpiresAt < SYSDATETIME();

        IF EXISTS (SELECT 1 FROM @ExpiredIds)
        BEGIN
            UPDATE bs
            SET bs.SlotStatus = 'Released'
            FROM booking.BookingSlots AS bs
            INNER JOIN @ExpiredIds AS e ON e.BookingID = bs.BookingID
            WHERE bs.SlotStatus IN ('Held', 'Booked');
        END;

        COMMIT TRAN;
        IF @ReturnResult = 1
            SELECT COUNT(*) AS ExpiredCount FROM @ExpiredIds;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRAN;
        THROW;
    END CATCH;
END;
GO

-- ============================================================================
-- SP 2: Create Booking (Atomic, Concurrency-Safe, Table Variable, Dynamic Price)
-- ============================================================================
CREATE OR ALTER PROCEDURE booking.usp_CreateBooking
    @BranchID                 INT,
    @CustomerID               INT            = NULL,
    @GuestName                NVARCHAR(100)  = NULL,
    @GuestPhone               VARCHAR(15),
    @BookingChannel           VARCHAR(15)    = 'Online',
    @PaymentTerm              VARCHAR(15)    = 'Prepaid',
    @VoucherCode              VARCHAR(30)    = NULL,
    @SlotsJson                NVARCHAR(MAX),
    @Note                     NVARCHAR(500)  = NULL,
    @CreatedByStaffID         INT            = NULL,
    @RecurringPlanID          INT            = NULL,
    @RecurringDiscountPercent DECIMAL(5,2)   = 0
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    -- Clean up expired holds first
    EXEC booking.usp_ExpireUnpaidBookings;

    -- Table Variable for requested slots
    DECLARE @RequestedSlots TABLE (
        CourtID   INT           NOT NULL,
        PlayDate  DATE          NOT NULL,
        SlotID    INT           NOT NULL,
        CourtType VARCHAR(20)   NULL,
        UnitPrice DECIMAL(12,0) NOT NULL DEFAULT (0),
        PRIMARY KEY (CourtID, PlayDate, SlotID)
    );

    INSERT INTO @RequestedSlots (CourtID, PlayDate, SlotID)
    SELECT DISTINCT
        CAST(JSON_VALUE(j.value, '$.court_id') AS INT),
        CAST(JSON_VALUE(j.value, '$.play_date') AS DATE),
        CAST(JSON_VALUE(j.value, '$.slot_id') AS INT)
    FROM OPENJSON(@SlotsJson) AS j;

    IF NOT EXISTS (SELECT 1 FROM @RequestedSlots)
        THROW 50013, 'NO_SLOTS_PROVIDED', 1;

    -- Enforce BR-02: single PlayDate per booking (no cross-midnight)
    IF (SELECT COUNT(DISTINCT PlayDate) FROM @RequestedSlots) > 1
        THROW 50004, 'CROSS_MIDNIGHT_NOT_ALLOWED', 1;

    -- Populate CourtType and validate active courts belong to BranchID
    UPDATE r
    SET r.CourtType = c.CourtType
    FROM @RequestedSlots AS r
    INNER JOIN org.Courts AS c
        ON c.CourtID = r.CourtID
       AND c.BranchID = @BranchID
       AND c.Status = 'Active'
       AND c.IsDeleted = 0;

    IF EXISTS (SELECT 1 FROM @RequestedSlots WHERE CourtType IS NULL)
        THROW 50004, 'INVALID_OR_INACTIVE_COURT', 1;

    -- Validate not in the past
    IF EXISTS (
        SELECT 1
        FROM @RequestedSlots AS r
        INNER JOIN org.TimeSlots AS ts ON ts.SlotID = r.SlotID
        WHERE DATEADD(SECOND, DATEDIFF(SECOND, CAST('00:00:00' AS TIME(0)), ts.StartTime), CAST(r.PlayDate AS DATETIME2(0))) < SYSDATETIME()
    )
        THROW 50005, 'SLOT_IN_PAST', 1;

    -- Validate within BranchOperatingHours
    IF EXISTS (
        SELECT 1
        FROM @RequestedSlots AS r
        INNER JOIN org.TimeSlots AS ts ON ts.SlotID = r.SlotID
        LEFT JOIN org.BranchOperatingHours AS oh
            ON oh.BranchID = @BranchID
           AND oh.DayType = CASE
                WHEN (((DATEPART(WEEKDAY, r.PlayDate) + @@DATEFIRST - 2) % 7) + 1) IN (6, 7) THEN 'Weekend'
                ELSE 'Weekday'
               END
        WHERE oh.OperatingHourID IS NULL
           OR ts.StartTime < oh.OpenTime
           OR ts.EndTime   > oh.CloseTime
    )
        THROW 50004, 'OUTSIDE_OPERATING_HOURS', 1;

    -- Validate not overlapping Active maintenance
    IF EXISTS (
        SELECT 1
        FROM @RequestedSlots AS r
        INNER JOIN org.CourtMaintenance AS cm
            ON cm.CourtID = r.CourtID
           AND cm.MaintenanceDate = r.PlayDate
           AND cm.Status = 'Active'
           AND r.SlotID BETWEEN cm.StartSlotID AND cm.EndSlotID
    )
        THROW 50009, 'COURT_UNDER_MAINTENANCE', 1;

    -- Validate Play-Now-Pay-Later eligibility (Gold/Platinum only)
    DECLARE @MemberDiscountPct DECIMAL(5,2) = 0;
    IF @CustomerID IS NOT NULL
    BEGIN
        DECLARE @AllowPayLater BIT = 0;
        DECLARE @MaxUnpaid INT = 0;

        SELECT
            @MemberDiscountPct = mt.DiscountPercent,
            @AllowPayLater     = mt.AllowPayLater,
            @MaxUnpaid         = mt.MaxUnpaidBookings,
            @GuestName         = COALESCE(@GuestName, cu.FullName),
            @GuestPhone        = COALESCE(NULLIF(@GuestPhone, ''), cu.Phone)
        FROM customer.Customers AS cu
        INNER JOIN customer.MembershipTiers AS mt ON mt.TierID = cu.TierID
        WHERE cu.CustomerID = @CustomerID AND cu.IsActive = 1 AND cu.IsDeleted = 0;

        IF @PaymentTerm = 'PayLater'
        BEGIN
            DECLARE @CurrentUnpaid INT;
            SELECT @CurrentUnpaid = COUNT(*)
            FROM booking.Bookings
            WHERE CustomerID = @CustomerID
              AND PaymentTerm = 'PayLater'
              AND Status IN ('Confirmed', 'CheckedIn');

            IF @AllowPayLater = 0 OR @CurrentUnpaid >= @MaxUnpaid
                THROW 50006, 'PAY_LATER_NOT_ELIGIBLE', 1;
        END;
    END
    ELSE IF @PaymentTerm = 'PayLater'
    BEGIN
        THROW 50006, 'PAY_LATER_NOT_ELIGIBLE', 1;
    END;

    -- Calculate exact 30-min UnitPrice snapshot per slot
    UPDATE r
    SET r.UnitPrice = org.fn_GetSlotUnitPrice(@BranchID, r.CourtType, r.PlayDate, r.SlotID)
    FROM @RequestedSlots AS r;

    DECLARE @CourtSubtotal     DECIMAL(14,0) = (SELECT SUM(UnitPrice) FROM @RequestedSlots);
    DECLARE @RecurringDiscount DECIMAL(14,0) = FLOOR(@CourtSubtotal * ISNULL(@RecurringDiscountPercent, 0) / 100.0);
    DECLARE @MemberDiscount    DECIMAL(14,0) = FLOOR(@CourtSubtotal * ISNULL(@MemberDiscountPct, 0) / 100.0);
    DECLARE @VoucherID         INT           = NULL;
    DECLARE @VoucherDiscount   DECIMAL(14,0) = 0;

    -- Validate Voucher if supplied
    IF NULLIF(LTRIM(RTRIM(@VoucherCode)), '') IS NOT NULL
    BEGIN
        DECLARE @VType VARCHAR(15), @VVal DECIMAL(12,0), @VMax DECIMAL(12,0),
                @VMin DECIMAL(12,0), @VMaxUse INT, @VUsed INT, @VPerUser INT;

        SELECT
            @VoucherID = VoucherID,
            @VType     = DiscountType,
            @VVal      = DiscountValue,
            @VMax      = MaxDiscountAmount,
            @VMin      = MinOrderAmount,
            @VMaxUse   = MaxUsage,
            @VUsed     = UsedCount,
            @VPerUser  = UsagePerUser
        FROM booking.Vouchers
        WHERE VoucherCode = @VoucherCode
          AND IsActive = 1
          AND SYSDATETIME() BETWEEN ValidFrom AND ValidTo;

        IF @VoucherID IS NULL OR @VUsed >= @VMaxUse OR @CourtSubtotal < @VMin
            THROW 50008, 'INVALID_VOUCHER', 1;

        DECLARE @UserVoucherCount INT;
        SELECT @UserVoucherCount = COUNT(*)
        FROM booking.VoucherUsages
        WHERE VoucherID = @VoucherID
          AND ((@CustomerID IS NOT NULL AND CustomerID = @CustomerID)
               OR (@CustomerID IS NULL AND GuestPhone = @GuestPhone));

        IF @UserVoucherCount >= @VPerUser
            THROW 50008, 'INVALID_VOUCHER', 1;

        IF @VType = 'Percent'
        BEGIN
            SET @VoucherDiscount = FLOOR(@CourtSubtotal * @VVal / 100.0);
            IF @VMax IS NOT NULL AND @VoucherDiscount > @VMax
                SET @VoucherDiscount = @VMax;
        END
        ELSE
            SET @VoucherDiscount = @VVal;
    END;

    DECLARE @HoldMins INT = ISNULL((SELECT TRY_CAST(SettingValue AS INT) FROM org.SystemSettings WHERE SettingKey = 'HoldTimeoutMinutes'), 15);
    DECLARE @InitialStatus VARCHAR(20) = CASE WHEN @PaymentTerm = 'PayLater' THEN 'Confirmed' ELSE 'PendingPayment' END;
    DECLARE @InitialSlotStatus VARCHAR(15) = CASE WHEN @PaymentTerm = 'PayLater' THEN 'Booked' ELSE 'Held' END;
    DECLARE @HoldExpires DATETIME2(0) = CASE WHEN @PaymentTerm = 'PayLater' THEN NULL ELSE DATEADD(MINUTE, @HoldMins, SYSDATETIME()) END;

    DECLARE @NewBookingID INT;
    DECLARE @BookingCode  VARCHAR(25);
    DECLARE @NewInvoiceID INT;
    DECLARE @InvoiceCode  VARCHAR(25);

    BEGIN TRY
        BEGIN TRAN;

        -- Concurrency Layer 1: Application Lock per Branch+PlayDate + UPDLOCK/HOLDLOCK check
        DECLARE @PlayDateStr VARCHAR(10) = CONVERT(VARCHAR(10), (SELECT TOP 1 PlayDate FROM @RequestedSlots), 120);
        DECLARE @LockResource NVARCHAR(100) = N'ShuttleSlot_Book_' + CAST(@BranchID AS NVARCHAR(10)) + N'_' + @PlayDateStr;
        EXEC sp_getapplock @Resource = @LockResource, @LockMode = 'Exclusive', @LockOwner = 'Transaction', @LockTimeout = 5000;

        IF EXISTS (
            SELECT 1
            FROM booking.BookingSlots AS bs WITH (UPDLOCK, HOLDLOCK)
            INNER JOIN @RequestedSlots AS r
                ON r.CourtID = bs.CourtID
               AND r.PlayDate = bs.PlayDate
               AND r.SlotID = bs.SlotID
            WHERE bs.SlotStatus IN ('Held', 'Booked')
        )
            THROW 50001, 'SLOT_ALREADY_BOOKED', 1;

        DECLARE @TmpCode VARCHAR(25) = 'SS-TMP-' + LEFT(REPLACE(CAST(NEWID() AS VARCHAR(36)), '-', ''), 12);

        INSERT INTO booking.Bookings (
            BookingCode, BranchID, CustomerID, GuestName, GuestPhone,
            RecurringPlanID, BookingChannel, PaymentTerm, Status,
            HoldExpiresAt, TotalCourtAmount, Note, CreatedByStaffID
        )
        VALUES (
            @TmpCode, @BranchID, @CustomerID, @GuestName, @GuestPhone,
            @RecurringPlanID, @BookingChannel, @PaymentTerm, @InitialStatus,
            @HoldExpires, @CourtSubtotal, @Note, @CreatedByStaffID
        );

        SET @NewBookingID = SCOPE_IDENTITY();
        SET @BookingCode = 'SS-' + CONVERT(VARCHAR(8), SYSDATETIME(), 112) + '-' + RIGHT('00000' + CAST(@NewBookingID AS VARCHAR(10)), 5);

        UPDATE booking.Bookings
        SET BookingCode = @BookingCode
        WHERE BookingID = @NewBookingID;

        -- Concurrency Layer 2: Filtered Unique Index UX_BookingSlots_NoDoubleBook
        INSERT INTO booking.BookingSlots (BookingID, CourtID, PlayDate, SlotID, UnitPrice, SlotStatus)
        SELECT @NewBookingID, CourtID, PlayDate, SlotID, UnitPrice, @InitialSlotStatus
        FROM @RequestedSlots;

        SET @InvoiceCode = 'INV-' + CONVERT(VARCHAR(8), SYSDATETIME(), 112) + '-' + RIGHT('00000' + CAST(@NewBookingID AS VARCHAR(10)), 5);

        INSERT INTO booking.Invoices (
            InvoiceCode, BookingID, BranchID, InvoiceDate,
            CourtSubtotal, MemberDiscount, VoucherDiscount, RecurringDiscount,
            PaidAmount, PaymentStatus
        )
        VALUES (
            @InvoiceCode, @NewBookingID, @BranchID, CAST(SYSDATETIME() AS DATE),
            @CourtSubtotal, @MemberDiscount, @VoucherDiscount, @RecurringDiscount,
            0, 'Unpaid'
        );

        SET @NewInvoiceID = SCOPE_IDENTITY();

        IF @VoucherID IS NOT NULL
        BEGIN
            INSERT INTO booking.VoucherUsages (VoucherID, CustomerID, GuestPhone, BookingID, DiscountApplied)
            VALUES (@VoucherID, @CustomerID, @GuestPhone, @NewBookingID, @VoucherDiscount);

            UPDATE booking.Vouchers
            SET UsedCount = UsedCount + 1
            WHERE VoucherID = @VoucherID;
        END;

        IF @PaymentTerm = 'PayLater' AND @CustomerID IS NOT NULL
        BEGIN
            INSERT INTO customer.Notifications (CustomerID, Title, Message, NotificationType, RelatedBookingID)
            VALUES (
                @CustomerID,
                N'Đặt sân thành công (Play-Now-Pay-Later)',
                N'Đơn ' + @BookingCode + N' đã được xác nhận với đặc quyền Hội viên. Bạn có thể thanh toán sau tại quầy.',
                'BookingConfirmed',
                @NewBookingID
            );
        END;

        COMMIT TRAN;

        SELECT
            b.BookingID,
            b.BookingCode,
            i.InvoiceID,
            i.InvoiceCode,
            b.Status,
            b.PaymentTerm,
            b.HoldExpiresAt,
            i.CourtSubtotal,
            i.MemberDiscount,
            i.VoucherDiscount,
            i.RecurringDiscount,
            i.TotalDiscount,
            i.FinalAmount
        FROM booking.Bookings AS b
        INNER JOIN booking.Invoices AS i ON i.BookingID = b.BookingID
        WHERE b.BookingID = @NewBookingID;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRAN;
        IF ERROR_NUMBER() IN (2601, 2627)
            THROW 50001, 'SLOT_ALREADY_BOOKED', 1;
        THROW;
    END CATCH;
END;
GO

-- ============================================================================
-- SP 3: Confirm Booking Payment (VietQR / Wallet / Walk-In Cash by Staff)
-- ============================================================================
CREATE OR ALTER PROCEDURE booking.usp_ConfirmBookingPayment
    @BookingID          INT,
    @PaymentMethod      VARCHAR(20),
    @ProcessedByStaffID INT = NULL,
    @TransactionRef     VARCHAR(60) = NULL
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    IF @PaymentMethod = 'Cash' AND @ProcessedByStaffID IS NULL
        THROW 50007, 'CASH_REQUIRES_STAFF', 1;

    BEGIN TRY
        BEGIN TRAN;

        DECLARE @Status VARCHAR(20), @HoldExp DATETIME2(0), @CustomerID INT,
                @BookingCode VARCHAR(25), @InvoiceID INT, @FinalAmount DECIMAL(14,0), @PaidAmount DECIMAL(14,0);

        SELECT
            @Status      = b.Status,
            @HoldExp     = b.HoldExpiresAt,
            @CustomerID  = b.CustomerID,
            @BookingCode = b.BookingCode,
            @InvoiceID   = i.InvoiceID,
            @FinalAmount = i.FinalAmount,
            @PaidAmount  = i.PaidAmount
        FROM booking.Bookings AS b WITH (UPDLOCK, HOLDLOCK)
        INNER JOIN booking.Invoices AS i WITH (UPDLOCK) ON i.BookingID = b.BookingID
        WHERE b.BookingID = @BookingID;

        IF @InvoiceID IS NULL
            THROW 50013, 'BOOKING_NOT_FOUND', 1;

        IF @Status = 'PendingPayment' AND @HoldExp IS NOT NULL AND @HoldExp < SYSDATETIME()
        BEGIN
            UPDATE booking.Bookings SET Status = 'Expired', UpdatedAt = SYSDATETIME() WHERE BookingID = @BookingID;
            UPDATE booking.BookingSlots SET SlotStatus = 'Released' WHERE BookingID = @BookingID;
            COMMIT TRAN;
            THROW 50002, 'BOOKING_HOLD_EXPIRED', 1;
        END;

        IF @Status NOT IN ('PendingPayment', 'Confirmed')
            THROW 50013, 'BOOKING_STATUS_INVALID_FOR_PAYMENT', 1;

        DECLARE @AmountDue DECIMAL(14,0) = @FinalAmount - @PaidAmount;
        IF @AmountDue < 0 SET @AmountDue = 0;

        IF @PaymentMethod = 'Wallet' AND @AmountDue > 0
        BEGIN
            IF @CustomerID IS NULL
                THROW 50003, 'WALLET_REQUIRES_CUSTOMER_ACCOUNT', 1;

            DECLARE @BalBefore DECIMAL(14,0);
            SELECT @BalBefore = WalletBalance
            FROM customer.Customers WITH (UPDLOCK, HOLDLOCK)
            WHERE CustomerID = @CustomerID;

            IF @BalBefore < @AmountDue
                THROW 50003, 'INSUFFICIENT_WALLET_BALANCE', 1;

            UPDATE customer.Customers
            SET WalletBalance = WalletBalance - @AmountDue
            WHERE CustomerID = @CustomerID;

            INSERT INTO customer.WalletTransactions (
                CustomerID, TransactionType, Amount, BalanceBefore, BalanceAfter, ReferenceCode, Note, CreatedByStaffID
            )
            VALUES (
                @CustomerID, 'BookingPayment', @AmountDue, @BalBefore, @BalBefore - @AmountDue,
                @BookingCode, N'Thanh toán đặt sân ' + @BookingCode, @ProcessedByStaffID
            );
        END;

        IF @AmountDue > 0
        BEGIN
            -- Trigger trg_Payments_UpdateLoyaltyAndTier will sync PaidAmount, PaymentStatus, TotalSpent, LoyaltyPoints & Tier!
            INSERT INTO booking.Payments (
                InvoiceID, TransactionType, PaymentMethod, Amount, Status, TransactionRef, ProcessedByStaffID
            )
            VALUES (
                @InvoiceID, 'Payment', @PaymentMethod, @AmountDue, 'Completed',
                COALESCE(@TransactionRef, 'PAY-' + @BookingCode), @ProcessedByStaffID
            );
        END
        ELSE
        BEGIN
            UPDATE booking.Invoices SET PaymentStatus = 'Paid', UpdatedAt = SYSDATETIME() WHERE InvoiceID = @InvoiceID;
        END;

        UPDATE booking.Bookings
        SET Status = 'Confirmed', HoldExpiresAt = NULL, UpdatedAt = SYSDATETIME()
        WHERE BookingID = @BookingID;

        UPDATE booking.BookingSlots
        SET SlotStatus = 'Booked'
        WHERE BookingID = @BookingID AND SlotStatus = 'Held';

        IF @CustomerID IS NOT NULL
        BEGIN
            INSERT INTO customer.Notifications (CustomerID, Title, Message, NotificationType, RelatedBookingID)
            VALUES (
                @CustomerID,
                N'Xác nhận đặt sân thành công',
                N'Đơn đặt sân ' + @BookingCode + N' đã được thanh toán và xác nhận.',
                'BookingConfirmed',
                @BookingID
            );
        END;

        COMMIT TRAN;

        SELECT b.BookingID, b.BookingCode, b.Status, i.InvoiceID, i.FinalAmount, i.PaidAmount, i.PaymentStatus
        FROM booking.Bookings AS b
        INNER JOIN booking.Invoices AS i ON i.BookingID = b.BookingID
        WHERE b.BookingID = @BookingID;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRAN;
        THROW;
    END CATCH;
END;
GO

-- ============================================================================
-- SP 4: Cancel Booking & Automatic Refund (Policy 24h=100%, 6-24h=50%, <6h=0%)
-- ============================================================================
CREATE OR ALTER PROCEDURE booking.usp_CancelBooking
    @BookingID           INT,
    @CancelledByActor    NVARCHAR(100),
    @IsMaintenanceCancel BIT = 0,
    @Reason              NVARCHAR(255) = NULL
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    BEGIN TRY
        BEGIN TRAN;

        DECLARE @Status VARCHAR(20), @CustomerID INT, @BookingCode VARCHAR(25),
                @InvoiceID INT, @PaidAmount DECIMAL(14,0);

        SELECT
            @Status      = b.Status,
            @CustomerID  = b.CustomerID,
            @BookingCode = b.BookingCode,
            @InvoiceID   = i.InvoiceID,
            @PaidAmount  = i.PaidAmount
        FROM booking.Bookings AS b WITH (UPDLOCK, HOLDLOCK)
        INNER JOIN booking.Invoices AS i WITH (UPDLOCK) ON i.BookingID = b.BookingID
        WHERE b.BookingID = @BookingID;

        IF @InvoiceID IS NULL
            THROW 50013, 'BOOKING_NOT_FOUND', 1;

        IF @Status NOT IN ('PendingPayment', 'Confirmed')
            THROW 50013, 'CANCEL_OR_RESCHEDULE_NOT_ALLOWED', 1;

        DECLARE @EarliestPlay DATETIME2(0);
        SELECT @EarliestPlay = MIN(
            DATEADD(SECOND, DATEDIFF(SECOND, CAST('00:00:00' AS TIME(0)), ts.StartTime), CAST(bs.PlayDate AS DATETIME2(0)))
        )
        FROM booking.BookingSlots AS bs
        INNER JOIN org.TimeSlots AS ts ON ts.SlotID = bs.SlotID
        WHERE bs.BookingID = @BookingID AND bs.SlotStatus IN ('Held', 'Booked');

        DECLARE @RefundRate DECIMAL(4,2) = booking.fn_CalculateRefundRate(COALESCE(@EarliestPlay, SYSDATETIME()), SYSDATETIME(), @IsMaintenanceCancel);
        DECLARE @RefundAmount DECIMAL(14,0) = FLOOR(@PaidAmount * @RefundRate);

        UPDATE booking.Bookings
        SET Status = 'Cancelled',
            NeedsReassignment = 0,
            Note = COALESCE(Note + N' | ', N'') + N'Hủy: ' + COALESCE(@Reason, N'Theo yêu cầu'),
            UpdatedAt = SYSDATETIME()
        WHERE BookingID = @BookingID;

        UPDATE booking.BookingSlots
        SET SlotStatus = 'Released'
        WHERE BookingID = @BookingID AND SlotStatus IN ('Held', 'Booked');

        IF @RefundAmount > 0
        BEGIN
            IF @CustomerID IS NOT NULL
            BEGIN
                DECLARE @BalBefore DECIMAL(14,0);
                SELECT @BalBefore = WalletBalance
                FROM customer.Customers WITH (UPDLOCK, HOLDLOCK)
                WHERE CustomerID = @CustomerID;

                UPDATE customer.Customers
                SET WalletBalance = WalletBalance + @RefundAmount
                WHERE CustomerID = @CustomerID;

                INSERT INTO customer.WalletTransactions (
                    CustomerID, TransactionType, Amount, BalanceBefore, BalanceAfter, ReferenceCode, Note
                )
                VALUES (
                    @CustomerID, 'Refund', @RefundAmount, @BalBefore, @BalBefore + @RefundAmount,
                    @BookingCode, N'Hoàn tiền hủy đơn ' + @BookingCode + N' (' + CAST(CAST(@RefundRate * 100 AS INT) AS NVARCHAR(5)) + N'%)'
                );

                INSERT INTO booking.Payments (InvoiceID, TransactionType, PaymentMethod, Amount, Status, TransactionRef)
                VALUES (@InvoiceID, 'Refund', 'Wallet', @RefundAmount, 'Completed', 'REF-' + @BookingCode);

                INSERT INTO customer.Notifications (CustomerID, Title, Message, NotificationType, RelatedBookingID)
                VALUES (
                    @CustomerID,
                    N'Hoàn tiền hủy sân thành công',
                    N'Đơn ' + @BookingCode + N' đã hủy. Số tiền ' + FORMAT(@RefundAmount, 'N0') + N'đ đã được hoàn vào Ví.',
                    'RefundProcessed',
                    @BookingID
                );
            END
            ELSE
            BEGIN
                INSERT INTO booking.Payments (InvoiceID, TransactionType, PaymentMethod, Amount, Status, TransactionRef)
                VALUES (@InvoiceID, 'Refund', 'BankTransfer', @RefundAmount, 'PendingBankTransfer', 'REF-' + @BookingCode);
            END;

            UPDATE booking.Invoices
            SET PaymentStatus = 'Refunded', UpdatedAt = SYSDATETIME()
            WHERE InvoiceID = @InvoiceID;
        END;

        INSERT INTO audit.AuditLogs (TableName, RecordID, ActionType, OldValues, NewValues, ChangedByActor)
        VALUES (
            'booking.Bookings',
            CAST(@BookingID AS VARCHAR(50)),
            'CANCEL',
            N'{"Status":"' + @Status + N'"}',
            N'{"Status":"Cancelled","RefundRate":' + CAST(@RefundRate AS NVARCHAR(10)) + N',"RefundAmount":' + CAST(@RefundAmount AS NVARCHAR(20)) + N'}',
            @CancelledByActor
        );

        COMMIT TRAN;

        SELECT @BookingID AS BookingID, @BookingCode AS BookingCode, 'Cancelled' AS Status,
               @RefundRate AS RefundRate, @RefundAmount AS RefundAmount;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRAN;
        THROW;
    END CATCH;
END;
GO

-- ============================================================================
-- SP 5: Reschedule Booking (Atomic release old slots + lock new slots + diff)
-- ============================================================================
CREATE OR ALTER PROCEDURE booking.usp_RescheduleBooking
    @BookingID    INT,
    @NewSlotsJson NVARCHAR(MAX),
    @Actor        NVARCHAR(100),
    @IsStaff      BIT = 0
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    DECLARE @NewSlots TABLE (
        CourtID   INT           NOT NULL,
        PlayDate  DATE          NOT NULL,
        SlotID    INT           NOT NULL,
        CourtType VARCHAR(20)   NULL,
        UnitPrice DECIMAL(12,0) NOT NULL DEFAULT (0),
        PRIMARY KEY (CourtID, PlayDate, SlotID)
    );

    INSERT INTO @NewSlots (CourtID, PlayDate, SlotID)
    SELECT DISTINCT
        CAST(JSON_VALUE(j.value, '$.court_id') AS INT),
        CAST(JSON_VALUE(j.value, '$.play_date') AS DATE),
        CAST(JSON_VALUE(j.value, '$.slot_id') AS INT)
    FROM OPENJSON(@NewSlotsJson) AS j;

    IF NOT EXISTS (SELECT 1 FROM @NewSlots)
        THROW 50013, 'NO_SLOTS_PROVIDED', 1;

    BEGIN TRY
        BEGIN TRAN;

        DECLARE @BranchID INT, @Status VARCHAR(20), @CustomerID INT, @BookingCode VARCHAR(25),
                @InvoiceID INT, @OldPaid DECIMAL(14,0);

        SELECT
            @BranchID    = b.BranchID,
            @Status      = b.Status,
            @CustomerID  = b.CustomerID,
            @BookingCode = b.BookingCode,
            @InvoiceID   = i.InvoiceID,
            @OldPaid     = i.PaidAmount
        FROM booking.Bookings AS b WITH (UPDLOCK, HOLDLOCK)
        INNER JOIN booking.Invoices AS i WITH (UPDLOCK) ON i.BookingID = b.BookingID
        WHERE b.BookingID = @BookingID;

        IF @Status <> 'Confirmed'
            THROW 50013, 'CANCEL_OR_RESCHEDULE_NOT_ALLOWED', 1;

        IF @IsStaff = 0
        BEGIN
            DECLARE @EarliestPlay DATETIME2(0);
            SELECT @EarliestPlay = MIN(DATEADD(SECOND, DATEDIFF(SECOND, CAST('00:00:00' AS TIME(0)), ts.StartTime), CAST(bs.PlayDate AS DATETIME2(0))))
            FROM booking.BookingSlots AS bs
            INNER JOIN org.TimeSlots AS ts ON ts.SlotID = bs.SlotID
            WHERE bs.BookingID = @BookingID AND bs.SlotStatus = 'Booked';

            IF DATEDIFF(HOUR, SYSDATETIME(), @EarliestPlay) < 6
                THROW 50013, 'CANCEL_OR_RESCHEDULE_NOT_ALLOWED', 1;
        END;

        UPDATE r
        SET r.CourtType = c.CourtType
        FROM @NewSlots AS r
        INNER JOIN org.Courts AS c ON c.CourtID = r.CourtID AND c.BranchID = @BranchID AND c.Status = 'Active' AND c.IsDeleted = 0;

        IF EXISTS (SELECT 1 FROM @NewSlots WHERE CourtType IS NULL)
            THROW 50004, 'INVALID_OR_INACTIVE_COURT', 1;

        UPDATE r
        SET r.UnitPrice = org.fn_GetSlotUnitPrice(@BranchID, r.CourtType, r.PlayDate, r.SlotID)
        FROM @NewSlots AS r;

        -- Release old slots first inside the same transaction
        UPDATE booking.BookingSlots
        SET SlotStatus = 'Released'
        WHERE BookingID = @BookingID AND SlotStatus IN ('Held', 'Booked');

        -- Lock new slots
        IF EXISTS (
            SELECT 1
            FROM booking.BookingSlots AS bs WITH (UPDLOCK, HOLDLOCK)
            INNER JOIN @NewSlots AS r ON r.CourtID = bs.CourtID AND r.PlayDate = bs.PlayDate AND r.SlotID = bs.SlotID
            WHERE bs.SlotStatus IN ('Held', 'Booked')
        )
            THROW 50001, 'SLOT_ALREADY_BOOKED', 1;

        INSERT INTO booking.BookingSlots (BookingID, CourtID, PlayDate, SlotID, UnitPrice, SlotStatus)
        SELECT @BookingID, CourtID, PlayDate, SlotID, UnitPrice, 'Booked'
        FROM @NewSlots;

        -- Sync payment status based on new FinalAmount vs OldPaid (Trigger already synced CourtSubtotal)
        DECLARE @NewFinal DECIMAL(14,0);
        SELECT @NewFinal = FinalAmount FROM booking.Invoices WHERE InvoiceID = @InvoiceID;

        DECLARE @PriceDiff DECIMAL(14,0) = @NewFinal - @OldPaid;

        IF @PriceDiff < 0 AND @CustomerID IS NOT NULL
        BEGIN
            DECLARE @RefundDiff DECIMAL(14,0) = ABS(@PriceDiff);
            DECLARE @BalBefore DECIMAL(14,0);
            SELECT @BalBefore = WalletBalance FROM customer.Customers WITH (UPDLOCK) WHERE CustomerID = @CustomerID;
            UPDATE customer.Customers SET WalletBalance = WalletBalance + @RefundDiff WHERE CustomerID = @CustomerID;
            INSERT INTO customer.WalletTransactions (CustomerID, TransactionType, Amount, BalanceBefore, BalanceAfter, ReferenceCode, Note)
            VALUES (@CustomerID, 'Refund', @RefundDiff, @BalBefore, @BalBefore + @RefundDiff, @BookingCode, N'Hoàn chênh lệch đổi lịch ' + @BookingCode);
            UPDATE booking.Invoices SET PaidAmount = @NewFinal, PaymentStatus = 'Paid', UpdatedAt = SYSDATETIME() WHERE InvoiceID = @InvoiceID;
        END
        ELSE IF @PriceDiff > 0
        BEGIN
            UPDATE booking.Invoices SET PaymentStatus = 'PartiallyPaid', UpdatedAt = SYSDATETIME() WHERE InvoiceID = @InvoiceID;
        END;

        UPDATE booking.Bookings SET UpdatedAt = SYSDATETIME() WHERE BookingID = @BookingID;

        COMMIT TRAN;

        SELECT @BookingID AS BookingID, @BookingCode AS BookingCode, @NewFinal AS NewFinalAmount, @OldPaid AS PaidAmount, @PriceDiff AS PriceDifference;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRAN;
        IF ERROR_NUMBER() IN (2601, 2627)
            THROW 50001, 'SLOT_ALREADY_BOOKED', 1;
        THROW;
    END CATCH;
END;
GO

-- ============================================================================
-- SP 6: Create Recurring Booking (Skip Conflicts + 5% Recurring Discount)
-- ============================================================================
CREATE OR ALTER PROCEDURE booking.usp_CreateRecurringBooking
    @BranchID       INT,
    @CustomerID     INT           = NULL,
    @GuestName      NVARCHAR(100) = NULL,
    @GuestPhone     VARCHAR(15),
    @CourtID        INT,
    @DaysOfWeekCsv  VARCHAR(20),
    @StartDate      DATE,
    @EndDate        DATE,
    @StartSlotID    INT,
    @EndSlotID      INT,
    @PaymentTerm    VARCHAR(15)   = 'Prepaid',
    @SkipConflicts  BIT           = 1
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    EXEC booking.usp_ExpireUnpaidBookings;

    DECLARE @DiscPct DECIMAL(5,2) = ISNULL((SELECT TRY_CAST(SettingValue AS DECIMAL(5,2)) FROM org.SystemSettings WHERE SettingKey = 'RecurringDiscountPercent'), 5.00);
    DECLARE @PlanCode VARCHAR(25) = 'REC-' + CONVERT(VARCHAR(8), SYSDATETIME(), 112) + '-' + LEFT(REPLACE(CAST(NEWID() AS VARCHAR(36)), '-', ''), 6);

    DECLARE @Results TABLE (
        PlayDate     DATE        NOT NULL,
        Outcome      VARCHAR(20) NOT NULL,
        BookingID    INT         NULL,
        BookingCode  VARCHAR(25) NULL,
        FinalAmount  DECIMAL(14,0) NULL
    );

    DECLARE @PlanID INT;
    INSERT INTO booking.RecurringPlans (
        PlanCode, BranchID, CustomerID, GuestName, GuestPhone, CourtID,
        DaysOfWeekCsv, StartDate, EndDate, StartSlotID, EndSlotID, DiscountPercent
    )
    VALUES (
        @PlanCode, @BranchID, @CustomerID, @GuestName, @GuestPhone, @CourtID,
        @DaysOfWeekCsv, @StartDate, @EndDate, @StartSlotID, @EndSlotID, @DiscPct
    );
    SET @PlanID = SCOPE_IDENTITY();

    DECLARE @Dates TABLE (RowNum INT IDENTITY(1,1) PRIMARY KEY, PlayDate DATE NOT NULL);
    INSERT INTO @Dates (PlayDate)
    SELECT PlayDate
    FROM booking.fn_ExpandRecurringDates(@StartDate, @EndDate, @DaysOfWeekCsv)
    ORDER BY PlayDate;

    DECLARE @i INT = 1, @n INT = (SELECT COUNT(*) FROM @Dates);
    DECLARE @CurrDate DATE;

    WHILE @i <= @n
    BEGIN
        SELECT @CurrDate = PlayDate FROM @Dates WHERE RowNum = @i;

        DECLARE @HasConflict BIT = 0;
        IF EXISTS (
            SELECT 1 FROM booking.BookingSlots
            WHERE CourtID = @CourtID AND PlayDate = @CurrDate
              AND SlotID BETWEEN @StartSlotID AND @EndSlotID
              AND SlotStatus IN ('Held', 'Booked')
        ) OR EXISTS (
            SELECT 1 FROM org.CourtMaintenance
            WHERE CourtID = @CourtID AND MaintenanceDate = @CurrDate AND Status = 'Active'
              AND NOT (EndSlotID < @StartSlotID OR StartSlotID > @EndSlotID)
        )
            SET @HasConflict = 1;

        IF @HasConflict = 1
        BEGIN
            IF @SkipConflicts = 0
                THROW 50001, 'SLOT_ALREADY_BOOKED', 1;

            INSERT INTO @Results (PlayDate, Outcome) VALUES (@CurrDate, 'SkippedConflict');
        END
        ELSE
        BEGIN
            DECLARE @SlotsJson NVARCHAR(MAX) = (
                SELECT @CourtID AS court_id, CONVERT(VARCHAR(10), @CurrDate, 120) AS play_date, SlotID AS slot_id
                FROM org.TimeSlots
                WHERE SlotID BETWEEN @StartSlotID AND @EndSlotID
                FOR JSON PATH
            );

            DECLARE @Created TABLE (
                BookingID INT, BookingCode VARCHAR(25), InvoiceID INT, InvoiceCode VARCHAR(25),
                Status VARCHAR(20), PaymentTerm VARCHAR(15), HoldExpiresAt DATETIME2(0),
                CourtSubtotal DECIMAL(14,0), MemberDiscount DECIMAL(14,0), VoucherDiscount DECIMAL(14,0),
                RecurringDiscount DECIMAL(14,0), TotalDiscount DECIMAL(14,0), FinalAmount DECIMAL(14,0)
            );
            DELETE FROM @Created;

            BEGIN TRY
                INSERT INTO @Created
                EXEC booking.usp_CreateBooking
                    @BranchID = @BranchID, @CustomerID = @CustomerID,
                    @GuestName = @GuestName, @GuestPhone = @GuestPhone,
                    @BookingChannel = 'Recurring', @PaymentTerm = @PaymentTerm,
                    @SlotsJson = @SlotsJson, @RecurringPlanID = @PlanID,
                    @RecurringDiscountPercent = @DiscPct;

                INSERT INTO @Results (PlayDate, Outcome, BookingID, BookingCode, FinalAmount)
                SELECT @CurrDate, 'Created', BookingID, BookingCode, FinalAmount FROM @Created;
            END TRY
            BEGIN CATCH
                INSERT INTO @Results (PlayDate, Outcome) VALUES (@CurrDate, 'SkippedError');
            END CATCH;
        END;

        SET @i = @i + 1;
    END;

    SELECT @PlanID AS RecurringPlanID, @PlanCode AS PlanCode, @DiscPct AS DiscountPercent,
           SUM(CASE WHEN Outcome = 'Created' THEN 1 ELSE 0 END) AS CreatedCount,
           SUM(CASE WHEN Outcome <> 'Created' THEN 1 ELSE 0 END) AS SkippedCount,
           ISNULL(SUM(FinalAmount), 0) AS TotalFinalAmount
    FROM @Results;

    SELECT * FROM @Results ORDER BY PlayDate;
END;
GO

-- ============================================================================
-- SP 7: Create Maintenance & Detect Conflicts + Suggest Free Replacement Courts
-- ============================================================================
CREATE OR ALTER PROCEDURE org.usp_CreateMaintenanceAndDetectConflicts
    @CourtID          INT,
    @MaintenanceDate  DATE,
    @StartSlotID      INT,
    @EndSlotID        INT,
    @Reason           NVARCHAR(255),
    @StaffID          INT
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    DECLARE @BranchID INT = (SELECT BranchID FROM org.Courts WHERE CourtID = @CourtID);
    DECLARE @Conflicts TABLE (BookingID INT PRIMARY KEY, BookingCode VARCHAR(25), CustomerID INT NULL);

    BEGIN TRY
        BEGIN TRAN;

        INSERT INTO @Conflicts (BookingID, BookingCode, CustomerID)
        SELECT DISTINCT b.BookingID, b.BookingCode, b.CustomerID
        FROM booking.BookingSlots AS bs
        INNER JOIN booking.Bookings AS b ON b.BookingID = bs.BookingID
        WHERE bs.CourtID = @CourtID
          AND bs.PlayDate = @MaintenanceDate
          AND bs.SlotID BETWEEN @StartSlotID AND @EndSlotID
          AND bs.SlotStatus IN ('Held', 'Booked')
          AND b.Status IN ('PendingPayment', 'Confirmed', 'CheckedIn');

        DECLARE @MaintStatus VARCHAR(20) = CASE WHEN EXISTS (SELECT 1 FROM @Conflicts) THEN 'PendingConflict' ELSE 'Active' END;

        INSERT INTO org.CourtMaintenance (CourtID, MaintenanceDate, StartSlotID, EndSlotID, Reason, Status, CreatedByStaffID)
        VALUES (@CourtID, @MaintenanceDate, @StartSlotID, @EndSlotID, @Reason, @MaintStatus, @StaffID);

        DECLARE @MaintenanceID INT = SCOPE_IDENTITY();

        IF @MaintStatus = 'PendingConflict'
        BEGIN
            UPDATE b
            SET b.NeedsReassignment = 1, b.UpdatedAt = SYSDATETIME()
            FROM booking.Bookings AS b
            INNER JOIN @Conflicts AS c ON c.BookingID = b.BookingID;

            INSERT INTO customer.Notifications (CustomerID, Title, Message, NotificationType, RelatedBookingID)
            SELECT
                c.CustomerID,
                N'Thông báo bảo trì sân - Đề xuất đổi sân miễn phí',
                N'Sân trong đơn ' + c.BookingCode + N' cần bảo trì đột xuất. Bạn có thể chọn đổi sang sân trống khác miễn phí (kể cả sân VIP) hoặc hủy hoàn 100% tiền.',
                'MaintenanceConflict',
                c.BookingID
            FROM @Conflicts AS c
            WHERE c.CustomerID IS NOT NULL;
        END;

        COMMIT TRAN;

        -- Result Set 1: Maintenance Summary
        SELECT @MaintenanceID AS MaintenanceID, @MaintStatus AS Status, (SELECT COUNT(*) FROM @Conflicts) AS ConflictCount;

        -- Result Set 2: Conflicting Bookings
        SELECT c.BookingID, c.BookingCode, b.GuestName, b.GuestPhone, b.Status
        FROM @Conflicts AS c
        INNER JOIN booking.Bookings AS b ON b.BookingID = c.BookingID;

        -- Result Set 3: Available Replacement Courts covering the entire maintenance window
        DECLARE @NeededSlots INT = (@EndSlotID - @StartSlotID + 1);
        SELECT ct.CourtID, ct.CourtCode, ct.CourtName, ct.CourtType, ct.SurfaceType
        FROM org.Courts AS ct
        INNER JOIN booking.fn_GetAvailableSlots(@BranchID, @MaintenanceDate) AS av
            ON av.CourtID = ct.CourtID
           AND av.SlotID BETWEEN @StartSlotID AND @EndSlotID
        WHERE ct.BranchID = @BranchID
          AND ct.CourtID <> @CourtID
          AND ct.Status = 'Active'
          AND ct.IsDeleted = 0
        GROUP BY ct.CourtID, ct.CourtCode, ct.CourtName, ct.CourtType, ct.SurfaceType
        HAVING COUNT(av.SlotID) = @NeededSlots;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRAN;
        THROW;
    END CATCH;
END;
GO

-- ============================================================================
-- SP 8: Reassign Court for Maintenance (Free Upgrade - Keeps Original UnitPrice)
-- ============================================================================
CREATE OR ALTER PROCEDURE booking.usp_ReassignCourtForMaintenance
    @BookingID  INT,
    @OldCourtID INT,
    @NewCourtID INT,
    @PlayDate   DATE,
    @Actor      NVARCHAR(100)
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    BEGIN TRY
        BEGIN TRAN;

        IF EXISTS (
            SELECT 1
            FROM booking.BookingSlots AS target WITH (UPDLOCK, HOLDLOCK)
            INNER JOIN booking.BookingSlots AS src
                ON src.BookingID = @BookingID
               AND src.CourtID = @OldCourtID
               AND src.PlayDate = @PlayDate
               AND src.SlotStatus IN ('Held', 'Booked')
               AND target.SlotID = src.SlotID
            WHERE target.CourtID = @NewCourtID
              AND target.PlayDate = @PlayDate
              AND target.SlotStatus IN ('Held', 'Booked')
        )
            THROW 50001, 'SLOT_ALREADY_BOOKED', 1;

        -- Update CourtID ONLY -> UnitPrice snapshot remains unchanged (free upgrade!)
        UPDATE booking.BookingSlots
        SET CourtID = @NewCourtID
        WHERE BookingID = @BookingID
          AND CourtID = @OldCourtID
          AND PlayDate = @PlayDate
          AND SlotStatus IN ('Held', 'Booked');

        UPDATE booking.Bookings
        SET NeedsReassignment = 0, UpdatedAt = SYSDATETIME()
        WHERE BookingID = @BookingID;

        -- Auto-activate any PendingConflict maintenance on @OldCourtID/@PlayDate if 0 conflicts remain
        UPDATE cm
        SET cm.Status = 'Active'
        FROM org.CourtMaintenance AS cm
        WHERE cm.CourtID = @OldCourtID
          AND cm.MaintenanceDate = @PlayDate
          AND cm.Status = 'PendingConflict'
          AND NOT EXISTS (
              SELECT 1
              FROM booking.BookingSlots AS bs
              WHERE bs.CourtID = cm.CourtID
                AND bs.PlayDate = cm.MaintenanceDate
                AND bs.SlotID BETWEEN cm.StartSlotID AND cm.EndSlotID
                AND bs.SlotStatus IN ('Held', 'Booked')
          );

        DECLARE @CustomerID INT, @BookingCode VARCHAR(25);
        SELECT @CustomerID = CustomerID, @BookingCode = BookingCode FROM booking.Bookings WHERE BookingID = @BookingID;

        IF @CustomerID IS NOT NULL
        BEGIN
            INSERT INTO customer.Notifications (CustomerID, Title, Message, NotificationType, RelatedBookingID)
            VALUES (
                @CustomerID,
                N'Đã chuyển sân thành công',
                N'Đơn ' + @BookingCode + N' đã được chuyển sang sân mới và giữ nguyên mức giá ban đầu.',
                'BookingConfirmed',
                @BookingID
            );
        END;

        INSERT INTO audit.AuditLogs (TableName, RecordID, ActionType, OldValues, NewValues, ChangedByActor)
        VALUES (
            'booking.BookingSlots',
            CAST(@BookingID AS VARCHAR(50)),
            'REASSIGN',
            N'{"CourtID":' + CAST(@OldCourtID AS NVARCHAR(10)) + N'}',
            N'{"CourtID":' + CAST(@NewCourtID AS NVARCHAR(10)) + N'}',
            @Actor
        );

        COMMIT TRAN;

        SELECT @BookingID AS BookingID, @OldCourtID AS OldCourtID, @NewCourtID AS NewCourtID, 'Reassigned' AS Result;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRAN;
        IF ERROR_NUMBER() IN (2601, 2627)
            THROW 50001, 'SLOT_ALREADY_BOOKED', 1;
        THROW;
    END CATCH;
END;
GO

-- ============================================================================
-- SP 9: POS Checkout & Complete Booking
-- ============================================================================
CREATE OR ALTER PROCEDURE pos.usp_CheckoutAndCompleteBooking
    @BookingID     INT,
    @PaymentMethod VARCHAR(20),
    @StaffID       INT
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    BEGIN TRY
        BEGIN TRAN;

        DECLARE @InvoiceID INT, @FinalAmount DECIMAL(14,0), @PaidAmount DECIMAL(14,0),
                @CustomerID INT, @BookingCode VARCHAR(25);

        SELECT
            @InvoiceID   = i.InvoiceID,
            @FinalAmount = i.FinalAmount,
            @PaidAmount  = i.PaidAmount,
            @CustomerID  = b.CustomerID,
            @BookingCode = b.BookingCode
        FROM booking.Bookings AS b WITH (UPDLOCK)
        INNER JOIN booking.Invoices AS i WITH (UPDLOCK) ON i.BookingID = b.BookingID
        WHERE b.BookingID = @BookingID;

        IF @InvoiceID IS NULL
            THROW 50013, 'BOOKING_NOT_FOUND', 1;

        IF EXISTS (SELECT 1 FROM pos.EquipmentRentals WHERE InvoiceID = @InvoiceID AND RentalStatus = 'Rented')
            THROW 50012, 'UNRETURNED_RENTALS', 1;

        DECLARE @Remaining DECIMAL(14,0) = @FinalAmount - @PaidAmount;
        IF @Remaining < 0 SET @Remaining = 0;

        IF @Remaining > 0
        BEGIN
            IF @PaymentMethod = 'Wallet'
            BEGIN
                IF @CustomerID IS NULL
                    THROW 50003, 'WALLET_REQUIRES_CUSTOMER_ACCOUNT', 1;

                DECLARE @BalBefore DECIMAL(14,0);
                SELECT @BalBefore = WalletBalance FROM customer.Customers WITH (UPDLOCK) WHERE CustomerID = @CustomerID;
                IF @BalBefore < @Remaining
                    THROW 50003, 'INSUFFICIENT_WALLET_BALANCE', 1;

                UPDATE customer.Customers SET WalletBalance = WalletBalance - @Remaining WHERE CustomerID = @CustomerID;
                INSERT INTO customer.WalletTransactions (CustomerID, TransactionType, Amount, BalanceBefore, BalanceAfter, ReferenceCode, Note, CreatedByStaffID)
                VALUES (@CustomerID, 'PosPayment', @Remaining, @BalBefore, @BalBefore - @Remaining, @BookingCode, N'Tất toán hóa đơn ' + @BookingCode, @StaffID);
            END;

            INSERT INTO booking.Payments (InvoiceID, TransactionType, PaymentMethod, Amount, Status, TransactionRef, ProcessedByStaffID)
            VALUES (@InvoiceID, 'Payment', @PaymentMethod, @Remaining, 'Completed', 'CHK-' + @BookingCode, @StaffID);
        END
        ELSE
        BEGIN
            UPDATE booking.Invoices SET PaymentStatus = 'Paid', UpdatedAt = SYSDATETIME() WHERE InvoiceID = @InvoiceID;
        END;

        UPDATE booking.Bookings
        SET Status = 'Completed', UpdatedAt = SYSDATETIME()
        WHERE BookingID = @BookingID;

        COMMIT TRAN;

        SELECT b.BookingID, b.BookingCode, b.Status, i.InvoiceID, i.FinalAmount, i.PaidAmount, i.PaymentStatus
        FROM booking.Bookings AS b
        INNER JOIN booking.Invoices AS i ON i.BookingID = b.BookingID
        WHERE b.BookingID = @BookingID;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRAN;
        THROW;
    END CATCH;
END;
GO

-- ============================================================================
-- SP 10: Customer Wallet TopUp
-- ============================================================================
CREATE OR ALTER PROCEDURE customer.usp_TopUpWallet
    @CustomerID INT,
    @Amount     DECIMAL(14,0),
    @StaffID    INT           = NULL,
    @Note       NVARCHAR(255) = N'Nạp tiền vào ví ShuttleSlot'
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    IF @Amount <= 0
        THROW 50013, 'INVALID_TOPUP_AMOUNT', 1;

    BEGIN TRY
        BEGIN TRAN;

        DECLARE @BalBefore DECIMAL(14,0);
        SELECT @BalBefore = WalletBalance
        FROM customer.Customers WITH (UPDLOCK, HOLDLOCK)
        WHERE CustomerID = @CustomerID AND IsDeleted = 0;

        IF @BalBefore IS NULL
            THROW 50013, 'CUSTOMER_NOT_FOUND', 1;

        UPDATE customer.Customers
        SET WalletBalance = WalletBalance + @Amount
        WHERE CustomerID = @CustomerID;

        INSERT INTO customer.WalletTransactions (
            CustomerID, TransactionType, Amount, BalanceBefore, BalanceAfter, ReferenceCode, Note, CreatedByStaffID
        )
        VALUES (
            @CustomerID, 'TopUp', @Amount, @BalBefore, @BalBefore + @Amount,
            'TOPUP-' + CONVERT(VARCHAR(8), SYSDATETIME(), 112), @Note, @StaffID
        );

        COMMIT TRAN;

        SELECT @CustomerID AS CustomerID, @BalBefore AS BalanceBefore, (@BalBefore + @Amount) AS BalanceAfter;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRAN;
        THROW;
    END CATCH;
END;
GO

-- ============================================================================
-- SP 11: Manager Analytics Showcase (Window Functions, Mean, Median, Mode, VAR, STDEV)
-- ============================================================================
CREATE OR ALTER PROCEDURE analytics.usp_GetManagerAnalytics
    @BranchID INT  = NULL,
    @FromDate DATE = NULL,
    @ToDate   DATE = NULL
AS
BEGIN
    SET NOCOUNT ON;

    IF @FromDate IS NULL SET @FromDate = DATEADD(DAY, -90, CAST(SYSDATETIME() AS DATE));
    IF @ToDate   IS NULL SET @ToDate   = CAST(SYSDATETIME() AS DATE);

    -- Result Set 1: KPI + Mean, Median (PERCENTILE_CONT), Variance (VAR), StdDev (STDEV)
    ;WITH PaidInvoices AS (
        SELECT i.InvoiceID, i.BranchID, i.InvoiceDate, i.FinalAmount, i.CourtSubtotal, i.PosSubtotal, i.RentalSubtotal
        FROM booking.Invoices AS i
        WHERE i.PaymentStatus = 'Paid'
          AND i.InvoiceDate BETWEEN @FromDate AND @ToDate
          AND (@BranchID IS NULL OR i.BranchID = @BranchID)
    ),
    InvoiceMedian AS (
        SELECT DISTINCT
            PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY CAST(FinalAmount AS FLOAT)) OVER () AS MedianInvoiceAmount
        FROM PaidInvoices
    ),
    DailyTotals AS (
        SELECT
            BranchID,
            InvoiceDate,
            TotalNetRevenue
        FROM analytics.vw_BranchDailyRevenue_Indexed WITH (NOEXPAND)
        WHERE InvoiceDate BETWEEN @FromDate AND @ToDate
          AND (@BranchID IS NULL OR BranchID = @BranchID)
    )
    SELECT
        ISNULL((SELECT COUNT(*) FROM PaidInvoices), 0)                                     AS TotalPaidInvoices,
        ISNULL((SELECT SUM(FinalAmount) FROM PaidInvoices), 0)                             AS TotalRevenue,
        ISNULL((SELECT SUM(CourtSubtotal) FROM PaidInvoices), 0)                           AS TotalCourtRevenue,
        ISNULL((SELECT SUM(PosSubtotal + RentalSubtotal) FROM PaidInvoices), 0)            AS TotalPosAndRentalRevenue,
        CAST(ISNULL((SELECT AVG(CAST(FinalAmount AS FLOAT)) FROM PaidInvoices), 0) AS DECIMAL(14,2)) AS MeanInvoiceAmount,
        CAST(ISNULL((SELECT TOP 1 MedianInvoiceAmount FROM InvoiceMedian), 0) AS DECIMAL(14,2))      AS MedianInvoiceAmount,
        CAST(ISNULL((SELECT VAR(CAST(TotalNetRevenue AS FLOAT)) FROM DailyTotals), 0) AS DECIMAL(18,2))  AS DailyRevenueVariance,
        CAST(ISNULL((SELECT STDEV(CAST(TotalNetRevenue AS FLOAT)) FROM DailyTotals), 0) AS DECIMAL(14,2)) AS DailyRevenueStdDev;

    -- Result Set 2: Peak Hour MODE (Most Frequently Booked Time Slot per Branch)
    ;WITH SlotCounts AS (
        SELECT
            b.BranchID,
            br.BranchName,
            ts.SlotID,
            CONVERT(VARCHAR(5), ts.StartTime, 108) AS StartTime,
            CONVERT(VARCHAR(5), ts.EndTime, 108)   AS EndTime,
            ts.TimeBand,
            COUNT(*) AS BookingCount,
            DENSE_RANK() OVER (PARTITION BY b.BranchID ORDER BY COUNT(*) DESC) AS ModeRank
        FROM booking.BookingSlots AS bs
        INNER JOIN booking.Bookings AS b ON b.BookingID = bs.BookingID
        INNER JOIN org.Branches AS br ON br.BranchID = b.BranchID
        INNER JOIN org.TimeSlots AS ts ON ts.SlotID = bs.SlotID
        WHERE bs.SlotStatus = 'Booked'
          AND b.Status IN ('Confirmed', 'CheckedIn', 'Completed')
          AND bs.PlayDate BETWEEN @FromDate AND @ToDate
          AND (@BranchID IS NULL OR b.BranchID = @BranchID)
        GROUP BY b.BranchID, br.BranchName, ts.SlotID, ts.StartTime, ts.EndTime, ts.TimeBand
    )
    SELECT BranchID, BranchName, SlotID, StartTime, EndTime, TimeBand, BookingCount
    FROM SlotCounts
    WHERE ModeRank = 1
    ORDER BY BranchID, SlotID;

    -- Result Set 3: Court Ranking per Branch using ROW_NUMBER, RANK, DENSE_RANK
    ;WITH CourtRev AS (
        SELECT
            c.BranchID,
            br.BranchName,
            c.CourtID,
            c.CourtCode,
            c.CourtName,
            c.CourtType,
            COUNT(bs.BookingSlotID) AS BookedSlots,
            ISNULL(SUM(bs.UnitPrice), 0) AS CourtRevenue
        FROM org.Courts AS c
        INNER JOIN org.Branches AS br ON br.BranchID = c.BranchID
        LEFT JOIN booking.BookingSlots AS bs
            ON bs.CourtID = c.CourtID
           AND bs.SlotStatus = 'Booked'
           AND bs.PlayDate BETWEEN @FromDate AND @ToDate
        WHERE c.IsDeleted = 0
          AND (@BranchID IS NULL OR c.BranchID = @BranchID)
        GROUP BY c.BranchID, br.BranchName, c.CourtID, c.CourtCode, c.CourtName, c.CourtType
    )
    SELECT
        BranchID, BranchName, CourtID, CourtCode, CourtName, CourtType,
        BookedSlots, CourtRevenue,
        ROW_NUMBER() OVER (PARTITION BY BranchID ORDER BY CourtRevenue DESC, CourtID ASC) AS RowNum,
        RANK()       OVER (PARTITION BY BranchID ORDER BY CourtRevenue DESC)              AS RankPos,
        DENSE_RANK() OVER (PARTITION BY BranchID ORDER BY CourtRevenue DESC)              AS DenseRankPos
    FROM CourtRev
    ORDER BY BranchID, RowNum;

    -- Result Set 4: Top 10 VIP Customers (DENSE_RANK)
    SELECT TOP (10)
        cu.CustomerID,
        cu.FullName,
        mt.TierName,
        cu.TotalSpent,
        cu.LoyaltyPoints,
        DENSE_RANK() OVER (ORDER BY cu.TotalSpent DESC) AS CustomerRank
    FROM customer.Customers AS cu
    INNER JOIN customer.MembershipTiers AS mt ON mt.TierID = cu.TierID
    WHERE cu.IsDeleted = 0
    ORDER BY cu.TotalSpent DESC;
END;
GO
