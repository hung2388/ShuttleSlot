-- ============================================================================
-- ShuttleSlot DB - 07_security_roles.sql
-- SQL Server Security Model: Schema + Role + GRANT / DENY / REVOKE
-- Uses CREATE USER ... WITHOUT LOGIN for seamless demo on Windows Auth Express
-- ============================================================================
USE [ShuttleSlotDB];
GO

-- 1. Create 4 Database Roles
IF DATABASE_PRINCIPAL_ID('role_customer')  IS NULL CREATE ROLE [role_customer];
IF DATABASE_PRINCIPAL_ID('role_staff')     IS NULL CREATE ROLE [role_staff];
IF DATABASE_PRINCIPAL_ID('role_manager')   IS NULL CREATE ROLE [role_manager];
IF DATABASE_PRINCIPAL_ID('role_sys_admin') IS NULL CREATE ROLE [role_sys_admin];
GO

-- 2. Create 4 Demo Users (WITHOUT LOGIN works on Windows Auth & Mixed Mode alike!)
/* Optional for Mixed Mode SQL Server Authentication:
   CREATE LOGIN [login_sys_admin_demo] WITH PASSWORD = N'StrongP@ss2026!';
   CREATE USER  [user_sys_admin_demo] FOR LOGIN [login_sys_admin_demo];
*/
IF DATABASE_PRINCIPAL_ID('user_customer_demo')  IS NULL CREATE USER [user_customer_demo]  WITHOUT LOGIN;
IF DATABASE_PRINCIPAL_ID('user_staff_demo')     IS NULL CREATE USER [user_staff_demo]     WITHOUT LOGIN;
IF DATABASE_PRINCIPAL_ID('user_manager_demo')   IS NULL CREATE USER [user_manager_demo]   WITHOUT LOGIN;
IF DATABASE_PRINCIPAL_ID('user_sys_admin_demo') IS NULL CREATE USER [user_sys_admin_demo] WITHOUT LOGIN;
GO

ALTER ROLE [role_customer]  ADD MEMBER [user_customer_demo];
ALTER ROLE [role_staff]     ADD MEMBER [user_staff_demo];
ALTER ROLE [role_manager]   ADD MEMBER [user_manager_demo];
ALTER ROLE [role_sys_admin] ADD MEMBER [user_sys_admin_demo];
GO

-- ============================================================================
-- 3. GRANT / DENY / REVOKE PERMISSIONS BY ROLE
-- ============================================================================

-- [A] role_customer: Read public catalog + Execute booking/wallet SPs ONLY
GRANT SELECT ON SCHEMA::org TO [role_customer];
DENY  SELECT ON org.StaffUsers TO [role_customer];
DENY  SELECT ON SCHEMA::audit TO [role_customer];
GRANT SELECT ON analytics.vw_BranchRatings TO [role_customer];
GRANT SELECT ON booking.fn_GetAvailableSlots TO [role_customer];
GRANT SELECT ON booking.fn_GetCommonFreeSlots TO [role_customer];
GRANT EXECUTE ON booking.usp_CreateBooking TO [role_customer];
GRANT EXECUTE ON booking.usp_ConfirmBookingPayment TO [role_customer];
GRANT EXECUTE ON booking.usp_CancelBooking TO [role_customer];
GRANT EXECUTE ON booking.usp_RescheduleBooking TO [role_customer];
GRANT EXECUTE ON customer.usp_TopUpWallet TO [role_customer];
DENY INSERT, UPDATE, DELETE ON booking.Bookings TO [role_customer];
DENY INSERT, UPDATE, DELETE ON booking.Invoices TO [role_customer];
GO

-- [B] role_staff: Counter operations, POS, Check-in, Checkout
GRANT SELECT ON SCHEMA::org TO [role_staff];
GRANT SELECT ON SCHEMA::booking TO [role_staff];
GRANT SELECT ON SCHEMA::pos TO [role_staff];
GRANT SELECT ON customer.Customers TO [role_staff];
GRANT SELECT ON customer.MembershipTiers TO [role_staff];
GRANT INSERT, UPDATE ON pos.InvoiceProductItems TO [role_staff];
GRANT INSERT, UPDATE ON pos.EquipmentRentals TO [role_staff];
GRANT EXECUTE ON booking.usp_CreateBooking TO [role_staff];
GRANT EXECUTE ON booking.usp_ConfirmBookingPayment TO [role_staff];
GRANT EXECUTE ON booking.usp_CancelBooking TO [role_staff];
GRANT EXECUTE ON booking.usp_ReassignCourtForMaintenance TO [role_staff];
GRANT EXECUTE ON pos.usp_CheckoutAndCompleteBooking TO [role_staff];
GRANT EXECUTE ON customer.usp_TopUpWallet TO [role_staff];
DENY UPDATE, DELETE ON org.PricingRules TO [role_staff];
DENY DELETE ON booking.Invoices TO [role_staff];
DENY SELECT ON SCHEMA::audit TO [role_staff];
-- Syllabus REVOKE demonstration: temporarily grant then revoke peak-hour analytics from Staff
GRANT SELECT ON analytics.vw_PeakHourStats TO [role_staff];
REVOKE SELECT ON analytics.vw_PeakHourStats FROM [role_staff];
GO

-- [C] role_manager: Full branch operations, pricing, maintenance, analytics
GRANT SELECT, INSERT, UPDATE ON org.Courts TO [role_manager];
GRANT SELECT, INSERT, UPDATE ON org.PricingRules TO [role_manager];
GRANT SELECT, INSERT, UPDATE ON org.CourtMaintenance TO [role_manager];
GRANT SELECT, INSERT, UPDATE ON pos.Products TO [role_manager];
GRANT SELECT, INSERT, UPDATE ON booking.Vouchers TO [role_manager];
GRANT SELECT ON SCHEMA::booking TO [role_manager];
GRANT SELECT ON SCHEMA::customer TO [role_manager];
GRANT SELECT, EXECUTE ON SCHEMA::analytics TO [role_manager];
GRANT EXECUTE ON org.usp_CreateMaintenanceAndDetectConflicts TO [role_manager];
GRANT EXECUTE ON booking.usp_ReassignCourtForMaintenance TO [role_manager];
DENY DELETE ON booking.Bookings TO [role_manager];
DENY DELETE ON booking.Payments TO [role_manager];
GO

-- [D] role_sys_admin: Infrastructure, Branches, Staff, Settings, AuditLogs
-- STRICT PRIVACY BOUNDARY: EXPLICIT DENY ON ALL CUSTOMER PII!
GRANT SELECT, INSERT, UPDATE ON org.Branches TO [role_sys_admin];
GRANT SELECT, INSERT, UPDATE ON org.BranchOperatingHours TO [role_sys_admin];
GRANT SELECT, INSERT, UPDATE ON org.StaffUsers TO [role_sys_admin];
GRANT SELECT, INSERT, UPDATE ON org.SystemSettings TO [role_sys_admin];
GRANT SELECT, INSERT, UPDATE ON org.Holidays TO [role_sys_admin];
GRANT SELECT ON org.Courts TO [role_sys_admin];
GRANT SELECT ON SCHEMA::pos TO [role_sys_admin];
GRANT SELECT ON SCHEMA::audit TO [role_sys_admin];
GRANT SELECT ON analytics.vw_BranchDailyRevenue_Indexed TO [role_sys_admin];
GRANT SELECT ON analytics.vw_PeakHourStats TO [role_sys_admin];

-- HARD PII DENY FOR SYSTEM ADMIN (Verified in Gate G2 TM-DB-18 & DB Lab Demo!)
DENY SELECT, INSERT, UPDATE, DELETE ON SCHEMA::customer TO [role_sys_admin];
DENY SELECT (GuestName, GuestPhone) ON booking.Bookings TO [role_sys_admin];
GO
