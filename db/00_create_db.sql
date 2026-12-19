-- ============================================================================
-- ShuttleSlot DB - 00_create_db.sql
-- Drops and recreates ShuttleSlotDB cleanly (SQL Server 2022 / 2025 Express)
-- ============================================================================
USE master;
GO

IF DB_ID(N'ShuttleSlotDB') IS NOT NULL
BEGIN
    ALTER DATABASE [ShuttleSlotDB] SET SINGLE_USER WITH ROLLBACK IMMEDIATE;
    DROP DATABASE [ShuttleSlotDB];
END;
GO

CREATE DATABASE [ShuttleSlotDB];
GO

ALTER DATABASE [ShuttleSlotDB] SET RECOVERY SIMPLE;
GO
