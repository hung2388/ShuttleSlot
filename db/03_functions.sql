-- ============================================================================
-- ShuttleSlot DB - 03_functions.sql
-- 3 Scalar Functions + 2 Inline TVFs (EXCEPT & INTERSECT) + 1 Multi-statement TVF (Table Variable)
-- ============================================================================
USE [ShuttleSlotDB];
GO

SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
GO

-- 1. Scalar Function: Determine DayCategory (Holiday > Weekend > Weekday)
-- Locale-independent ISO day of week: 1=Mon .. 6=Sat, 7=Sun
CREATE OR ALTER FUNCTION org.fn_GetDayCategory (
    @BranchID INT,
    @PlayDate DATE
)
RETURNS VARCHAR(15)
AS
BEGIN
    DECLARE @Result VARCHAR(15);
    DECLARE @IsoDow INT = ((DATEPART(WEEKDAY, @PlayDate) + @@DATEFIRST - 2) % 7) + 1;

    IF EXISTS (SELECT 1 FROM org.Holidays WHERE HolidayDate = @PlayDate)
        SET @Result = 'Holiday';
    ELSE IF @IsoDow IN (6, 7)
        SET @Result = 'Weekend';
    ELSE
        SET @Result = 'Weekday';

    RETURN @Result;
END;
GO

-- 2. Scalar Function: Calculate exact 30-min Slot UnitPrice
CREATE OR ALTER FUNCTION org.fn_GetSlotUnitPrice (
    @BranchID  INT,
    @CourtType VARCHAR(20),
    @PlayDate  DATE,
    @SlotID    INT
)
RETURNS DECIMAL(12,0)
AS
BEGIN
    DECLARE @DayCategory VARCHAR(15) = org.fn_GetDayCategory(@BranchID, @PlayDate);
    DECLARE @TimeBand    VARCHAR(20);
    DECLARE @Price       DECIMAL(12,0);

    SELECT @TimeBand = TimeBand
    FROM org.TimeSlots
    WHERE SlotID = @SlotID;

    SELECT TOP (1) @Price = PricePerSlot
    FROM org.PricingRules
    WHERE BranchID    = @BranchID
      AND CourtType   = @CourtType
      AND DayCategory = @DayCategory
      AND TimeBand    = @TimeBand
      AND IsActive    = 1;

    RETURN ISNULL(@Price, 0);
END;
GO

-- 3. Scalar Function: Calculate Refund Rate based on Cancellation Policy
CREATE OR ALTER FUNCTION booking.fn_CalculateRefundRate (
    @EarliestPlayDateTime DATETIME2(0),
    @CancelTime           DATETIME2(0),
    @IsMaintenanceCancel  BIT
)
RETURNS DECIMAL(4,2)
AS
BEGIN
    IF @IsMaintenanceCancel = 1
        RETURN 1.00;

    DECLARE @HoursBefore INT = DATEDIFF(HOUR, @CancelTime, @EarliestPlayDateTime);

    RETURN CASE
        WHEN @HoursBefore >= 24 THEN CAST(1.00 AS DECIMAL(4,2))
        WHEN @HoursBefore >= 6  THEN CAST(0.50 AS DECIMAL(4,2))
        ELSE CAST(0.00 AS DECIMAL(4,2))
    END;
END;
GO

-- 4. Inline TVF using Set Operation EXCEPT: Available Slots for a Branch on a Date
CREATE OR ALTER FUNCTION booking.fn_GetAvailableSlots (
    @BranchID INT,
    @PlayDate DATE
)
RETURNS TABLE
AS
RETURN
(
    -- Set A: All active courts x slots within branch operating hours
    SELECT c.CourtID, ts.SlotID
    FROM org.Courts AS c
    INNER JOIN org.BranchOperatingHours AS oh
        ON oh.BranchID = c.BranchID
       AND oh.DayType = CASE
            WHEN (((DATEPART(WEEKDAY, @PlayDate) + @@DATEFIRST - 2) % 7) + 1) IN (6, 7) THEN 'Weekend'
            ELSE 'Weekday'
           END
    INNER JOIN org.TimeSlots AS ts
        ON ts.StartTime >= oh.OpenTime
       AND ts.EndTime   <= oh.CloseTime
    WHERE c.BranchID  = @BranchID
      AND c.Status    = 'Active'
      AND c.IsDeleted = 0

    EXCEPT

    -- Set B: Already Held or Booked slots (ignoring expired holds)
    SELECT bs.CourtID, bs.SlotID
    FROM booking.BookingSlots AS bs
    INNER JOIN booking.Bookings AS b ON b.BookingID = bs.BookingID
    WHERE b.BranchID   = @BranchID
      AND bs.PlayDate  = @PlayDate
      AND bs.SlotStatus IN ('Held', 'Booked')
      AND NOT (b.Status = 'PendingPayment' AND b.HoldExpiresAt < SYSDATETIME())

    EXCEPT

    -- Set C: Active maintenance windows
    SELECT cm.CourtID, ts.SlotID
    FROM org.CourtMaintenance AS cm
    INNER JOIN org.Courts AS c ON c.CourtID = cm.CourtID
    INNER JOIN org.TimeSlots AS ts ON ts.SlotID BETWEEN cm.StartSlotID AND cm.EndSlotID
    WHERE c.BranchID         = @BranchID
      AND cm.MaintenanceDate = @PlayDate
      AND cm.Status          = 'Active'
);
GO

-- 5. Inline TVF using Set Operation INTERSECT: Common Free Slots across 2 Courts
CREATE OR ALTER FUNCTION booking.fn_GetCommonFreeSlots (
    @CourtID1 INT,
    @CourtID2 INT,
    @PlayDate DATE
)
RETURNS TABLE
AS
RETURN
(
    SELECT a1.SlotID
    FROM org.Courts AS c1
    CROSS APPLY booking.fn_GetAvailableSlots(c1.BranchID, @PlayDate) AS a1
    WHERE c1.CourtID = @CourtID1 AND a1.CourtID = @CourtID1

    INTERSECT

    SELECT a2.SlotID
    FROM org.Courts AS c2
    CROSS APPLY booking.fn_GetAvailableSlots(c2.BranchID, @PlayDate) AS a2
    WHERE c2.CourtID = @CourtID2 AND a2.CourtID = @CourtID2
);
GO

-- 6. Multi-statement TVF using Table Variable (@Dates): Expand Recurring Dates (max 90 days)
CREATE OR ALTER FUNCTION booking.fn_ExpandRecurringDates (
    @StartDate     DATE,
    @EndDate       DATE,
    @DaysOfWeekCsv VARCHAR(20)
)
RETURNS @Dates TABLE (
    PlayDate     DATE NOT NULL PRIMARY KEY,
    IsoDayOfWeek INT  NOT NULL
)
AS
BEGIN
    IF @StartDate IS NULL OR @EndDate IS NULL OR @EndDate < @StartDate
        RETURN;

    DECLARE @MaxEnd DATE = DATEADD(DAY, 90, @StartDate);
    IF @EndDate > @MaxEnd SET @EndDate = @MaxEnd;

    DECLARE @Curr DATE = @StartDate;
    DECLARE @Dow  INT;

    WHILE @Curr <= @EndDate
    BEGIN
        SET @Dow = ((DATEPART(WEEKDAY, @Curr) + @@DATEFIRST - 2) % 7) + 1;

        IF CHARINDEX(',' + CAST(@Dow AS VARCHAR(2)) + ',', ',' + REPLACE(@DaysOfWeekCsv, ' ', '') + ',') > 0
        BEGIN
            INSERT INTO @Dates (PlayDate, IsoDayOfWeek)
            VALUES (@Curr, @Dow);
        END;

        SET @Curr = DATEADD(DAY, 1, @Curr);
    END;

    RETURN;
END;
GO
