# ShuttleSlot — English Speaking Script & Defense Q&A Guide

> **Presentation:** `slides/ShuttleSlot_Presentation_EN.pptx` (27 Slides total: 17 Topic Sections including 9 Progressive Chen ERD Click-Through Slides + Thank You + 2 Backup Slides `B1–B2`)  
> **Pacing:** ~12–15 minutes (including 3–4 min Live Demo)  
> **Tip for PowerPoint:** Select Slides `7a–7e` and `8a–8d` in PowerPoint and optionally enable **Transitions → Morph (0.5s)** — because every Chen ERD shape is a native PowerPoint object, each click smoothly morphs the requirement callout box and draws the newly added red Chen ERD fragment!

---

## Slide-by-Slide Script

### Slide 1 — Cover (0:20)
- "Good morning/afternoon everyone. Our team presents **ShuttleSlot**, a multi-branch badminton court booking and management database system built on Microsoft SQL Server and FastAPI."

### Slide 2 — Problem Statement (0:50)
- "Real badminton chains still manage courts via phone calls and spreadsheets. That causes three major failures: double-bookings during 17:00–21:00 peak hours, pricing errors across 108 combinations of branch/court/day/time, and unmanaged cancellations, stock drift, and revenue tracking."
- "Our primary users are court players — both guests and members — supported by front-desk staff, branch managers, and system administrators."

### Slides 3–5 — Problem Specification (1:45 total)
- **Slide 3 (Booking Domain):** "Before drawing any diagram, we specify the exact data domain: Branches with Weekday/Weekend operating hours; Courts with type, surface, AC, and M-N Amenities; 36 fixed 30-minute TimeSlots; 4-dimensional Dynamic Pricing; and Customers with Membership Tiers plus phone-only Guest booking."
- **Slide 4 (Orders & Payments):** "One Booking locks one or more 30-minute slots with a snapshot UnitPrice; no two active bookings can share a court-date-slot; each Booking generates 1 Invoice with 1..N Payments/Refunds; at most 1 Voucher; plus optional weekly RecurringPlans."
- **Slide 5 (Operations):** "Staff belong to branches; branches sell consumables or rent gear recorded on Invoices; Managers schedule CourtMaintenance; Customers write one Review per completed Booking and receive Notifications; and the system logs Audit events."

### Slide 6 — Business Rules & Booking Lifecycle (0:55)
- "We enforce 6 strict business rules: 15-minute payment hold auto-expiry; 100% / 50% / 0% cancellation refund tiers at 24h and 6h; 100% refund on maintenance cancellations; Gold & Platinum Play-Now-Pay-Later limits; 5% recurring discount; and non-negative wallet & stock invariants."
- "Below is the Booking State Machine: `PendingPayment → Confirmed → CheckedIn → Completed`, with `Expired` and `Cancelled` releasing locked slots."

### Slides 7a → 7e — Progressive Chen ERD · Cluster 1: Core Booking & Billing (2:00)
- *(Click through each slide smoothly — the top box updates to the exact requirement while new red Chen shapes accumulate on the canvas!)*
  - **7a:** "From Requirement 1, we create `BRANCH` (underlined PK `BranchID`) linked `1–N` via diamond `has` to `OP. HOURS`."
  - **7b:** "Click: Requirement 2 adds `COURT` (`1–N` `contains`) and `AMENITY` (`M–N` `equipped`)."
  - **7c:** "Click: Requirement 3 introduces `PRICING RULE` (`1–N` from `BRANCH`) and fixed 30-minute `TIMESLOT`."
  - **7d:** "Click: Requirement 4 connects `TIER` → `CUSTOMER` → `BOOKING` → `BOOKING SLOT` (linked to `COURT` and `TIMESLOT`), storing `PlayDate` and snapshot `UnitPrice`, plus `VOUCHER`."
  - **7e:** "Click: Requirement 5 completes Cluster 1 with `BOOKING` `1–1` `INVOICE` and `1–N` `PAYMENT`."

### Slides 8a → 8d — Progressive Chen ERD · Cluster 2: Operations, POS & Feedback (1:30)
  - **8a:** "Now the operational cluster: `BRANCH` `1–N` `employs` `STAFF` (`StaffID`, `FullName`, `Username`, `Role`)."
  - **8b:** "Click: `BRANCH` `1–N` `stocks` `PRODUCT`, linked `M–N` (`buys / rents`) to `INVOICE` with relationship attributes `Qty` and `RetStatus`."
  - **8c:** "Click: `STAFF` `1–N` `schedules` `MAINTENANCE` locking `COURT`."
  - **8d:** "Click: Finally, `CUSTOMER` writes `REVIEW` (`1–1` with `BOOKING`), receives `NOTIFICATION`, and administrative actions write to `AUDIT LOG`."

### Slide 9 — Full Database Schema (27 Tables / 6 Schemas) (0:45)
- "Translating both Chen ERD clusters into SQL Server produces **27 physical tables + 1 Temporal History table** cleanly partitioned into **6 schemas**: `org`, `customer`, `booking`, `pos`, `audit`, and `analytics` (views & SPs only)."

### Slide 10 — From Business Rules to Physical Design (0:45)
- Walk through the 5 direct mappings: Multi-slot bookings → `1-N BookingSlots`; M-N Amenities → `CourtAmenities`; Zero double-booking → Filtered Unique Index; Historical price integrity → `BookingSlots.UnitPrice`; Price audit history → Temporal Table (`PricingRulesHistory`).

### Slide 11 — Normalization (1NF → 3NF) & Controlled Denormalization (0:50)
- "We normalize cleanly to **3NF**: atomic slot rows (1NF), zero partial dependencies (2NF), zero transitive dependencies across Tiers, TimeSlots, and Products (3NF)."
- "We also document two intentional trade-offs: cached subtotal columns kept strictly synchronized by Triggers/SPs + 5 `PERSISTED` computed columns, and one explicit 1NF exception (`DaysOfWeekCsv` expanded by TVF `fn_ExpandRecurringDates`)."

### Slide 12 — Constraints, Indexes & 50,000-Row Benchmark (1:00)
- "On 50,000 synthetic bookings and invoices (`db/09_benchmark_50k.sql`), our materialized Indexed View `WITH (NOEXPAND)` reduced yearly Branch 1 revenue reads from **152 pages down to 5 pages (-96.7%, 30.4× speedup)** and CPU from **16 ms to <1 ms**. Guest phone lookup via covering index `IX_Bookings_GuestPhone` touched just **4 pages**."

### Slide 13 — Database Programming (0:55)
- "All business invariants live in SQL Server: **11 Stored Procedures**, **6 set-based Multi-Row Triggers** (handling `inserted` & `deleted` via CTE — zero cursors, atomic oversell rollback `THROW 50010`), **6 Functions**, and **10 Views**."

### Slide 14 — Transaction & Concurrency (`usp_CreateBooking` · 10-Bot `@@SPID`) (1:00)
- "To prove double-booking is impossible under load, we fired 10 concurrent threads at Court 1 Slot 21. With 10 distinct SQL Server `@@SPID`s hitting within 4.6 ms, **exactly 1 succeeded (`201`) and 9 received `409 Conflict` (`50001 SLOT_ALREADY_BOOKED`)**, protected by `sp_getapplock`, `WITH (UPDLOCK, HOLDLOCK)`, and our Filtered Unique Index."

### Slide 15 — Database Security (0:55)
- "Passwords use bcrypt; all queries are parameterized (neutralizing `' OR 1=1 --` from 20 leaked courts to 0); payments are simulated with no card numbers stored; and `role_sys_admin` is explicitly `DENY`-ed access to `SCHEMA::customer` and `booking.Bookings(GuestName, GuestPhone)`, proven live via `EXECUTE AS USER` returning **SQL Server Error 229**."

### Slide 16 — Synchronization & Verification Gates (0:40)
- "Every web workflow maps 1-to-1 to Stored Procedures and core tables, backed by 4 automated verification gates (`G1–G4` + Member C reporting tests) passing **33 / 33** checks."

### Slide 17–18 — Live Demo & Q&A (3:30 + Q&A)
- Switch to `http://127.0.0.1:8000/` for the 4-step walkthrough; keep **Backup Slides B1 & B2** ready for verbatim `STATISTICS IO`, `G1–G4`, and `EXECUTE AS USER` output.
