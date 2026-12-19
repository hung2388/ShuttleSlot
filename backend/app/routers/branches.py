from __future__ import annotations

from datetime import date, datetime
from fastapi import APIRouter, HTTPException, Query

from backend.app.db.session import exec_sp_resultsets, query_all, query_one

router = APIRouter(prefix="/api", tags=["Branches & Availability"])


@router.get("/branches")
def list_branches():
    branches = query_all(
        """
        SELECT
            b.BranchID, b.BranchCode, b.BranchName, b.City, b.Address, b.Phone,
            b.Latitude, b.Longitude, b.IsActive,
            ISNULL(r.ReviewCount, 0) AS ReviewCount,
            ISNULL(r.AvgRating, 0)   AS AvgRating,
            (SELECT COUNT(*) FROM org.Courts c WHERE c.BranchID = b.BranchID AND c.Status = 'Active' AND c.IsDeleted = 0) AS ActiveCourtCount
        FROM org.Branches AS b
        LEFT JOIN analytics.vw_BranchRatings AS r ON r.BranchID = b.BranchID
        WHERE b.IsDeleted = 0 AND b.IsActive = 1
        ORDER BY b.BranchID
        """
    )
    hours = query_all("SELECT BranchID, DayType, OpenTime, CloseTime FROM org.BranchOperatingHours")
    hours_map: dict[int, dict[str, dict[str, str]]] = {}
    for h in hours:
        hours_map.setdefault(h["BranchID"], {})[h["DayType"]] = {
            "open_time": h["OpenTime"],
            "close_time": h["CloseTime"],
        }
    for b in branches:
        b["operating_hours"] = hours_map.get(b["BranchID"], {})
    return {"branches": branches}


@router.get("/branches/{branch_id}/pricing")
def get_branch_pricing(branch_id: int):
    branch = query_one("SELECT BranchID, BranchCode, BranchName, City FROM org.Branches WHERE BranchID = :bid AND IsDeleted = 0", {"bid": branch_id})
    if not branch:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy chi nhánh."})
    rules = query_all(
        """
        SELECT PricingRuleID, CourtType, DayCategory, TimeBand, PricePerSlot, IsActive
        FROM org.PricingRules
        WHERE BranchID = :bid AND IsActive = 1
        ORDER BY
            CASE CourtType WHEN 'Standard' THEN 1 WHEN 'VIP' THEN 2 ELSE 3 END,
            CASE DayCategory WHEN 'Weekday' THEN 1 WHEN 'Weekend' THEN 2 ELSE 3 END,
            CASE TimeBand WHEN 'OffPeak' THEN 1 WHEN 'Normal' THEN 2 WHEN 'Peak' THEN 3 ELSE 4 END
        """,
        {"bid": branch_id},
    )
    return {"branch": branch, "pricing_rules": rules}


@router.get("/branches/{branch_id}/grid")
def get_branch_grid(branch_id: int, play_date: date = Query(...)):
    # Clean up expired holds on demand
    exec_sp_resultsets("EXEC booking.usp_ExpireUnpaidBookings @ReturnResult = 0")

    branch = query_one("SELECT BranchID, BranchCode, BranchName, City FROM org.Branches WHERE BranchID = :bid AND IsDeleted = 0", {"bid": branch_id})
    if not branch:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy chi nhánh."})

    day_type = "Weekend" if play_date.isoweekday() in (6, 7) else "Weekday"
    op_hours = query_one(
        "SELECT OpenTime, CloseTime FROM org.BranchOperatingHours WHERE BranchID = :bid AND DayType = :dt",
        {"bid": branch_id, "dt": day_type},
    )
    if not op_hours:
        return {"branch": branch, "play_date": play_date.isoformat(), "slots": [], "courts": []}

    day_cat_row = query_one("SELECT org.fn_GetDayCategory(:bid, :pd) AS DayCategory", {"bid": branch_id, "pd": play_date})
    day_category = day_cat_row["DayCategory"]

    slots = query_all(
        """
        SELECT SlotID, StartTime, EndTime, SlotDurationMinutes, TimeBand
        FROM org.TimeSlots
        WHERE StartTime >= :ot AND EndTime <= :ct
        ORDER BY SlotID
        """,
        {"ot": op_hours["OpenTime"], "ct": op_hours["CloseTime"]},
    )

    courts = query_all(
        """
        SELECT CourtID, CourtCode, CourtName, CourtType, SurfaceType, Zone, IsIndoor, HasAC, Status
        FROM org.Courts
        WHERE BranchID = :bid AND IsDeleted = 0 AND Status = 'Active'
        ORDER BY CourtID
        """,
        {"bid": branch_id},
    )

    # Active pricing lookup for this branch + day_category
    prices = query_all(
        """
        SELECT CourtType, TimeBand, PricePerSlot
        FROM org.PricingRules
        WHERE BranchID = :bid AND DayCategory = :dc AND IsActive = 1
        """,
        {"bid": branch_id, "dc": day_category},
    )
    price_map = {(p["CourtType"], p["TimeBand"]): p["PricePerSlot"] for p in prices}

    # Occupied slots from vw_DailyCourtSchedule
    occupied = query_all(
        """
        SELECT CourtID, SlotID, SlotStatus, BookingCode
        FROM analytics.vw_DailyCourtSchedule
        WHERE BranchID = :bid AND PlayDate = :pd AND SlotStatus IN ('Held', 'Booked')
        """,
        {"bid": branch_id, "pd": play_date},
    )
    occ_map = {(o["CourtID"], o["SlotID"]): o for o in occupied}

    # Active maintenance windows
    maint_rows = query_all(
        """
        SELECT cm.CourtID, cm.StartSlotID, cm.EndSlotID, cm.Reason
        FROM org.CourtMaintenance AS cm
        INNER JOIN org.Courts AS c ON c.CourtID = cm.CourtID
        WHERE c.BranchID = :bid AND cm.MaintenanceDate = :pd AND cm.Status = 'Active'
        """,
        {"bid": branch_id, "pd": play_date},
    )
    maint_set: set[tuple[int, int]] = set()
    for m in maint_rows:
        for sid in range(m["StartSlotID"], m["EndSlotID"] + 1):
            maint_set.add((m["CourtID"], sid))

    now = datetime.now()
    court_rows = []
    for c in courts:
        cells = []
        for s in slots:
            slot_dt = datetime.strptime(f"{play_date.isoformat()} {s['StartTime']}", "%Y-%m-%d %H:%M")
            key = (c["CourtID"], s["SlotID"])
            if key in maint_set:
                cell_status = "Maintenance"
            elif key in occ_map:
                cell_status = occ_map[key]["SlotStatus"]  # Held or Booked
            elif slot_dt < now:
                cell_status = "Past"
            else:
                cell_status = "Available"

            cells.append({
                "slot_id": s["SlotID"],
                "start_time": s["StartTime"],
                "end_time": s["EndTime"],
                "time_band": s["TimeBand"],
                "price": price_map.get((c["CourtType"], s["TimeBand"]), 0),
                "status": cell_status,
            })
        court_rows.append({**c, "cells": cells})

    return {
        "branch": branch,
        "play_date": play_date.isoformat(),
        "day_category": day_category,
        "operating_hours": op_hours,
        "slots": slots,
        "courts": court_rows,
    }


@router.get("/branches/{branch_id}/available-slots")
def get_available_slots_tvf(branch_id: int, play_date: date = Query(...)):
    """Directly exercises Inline TVF booking.fn_GetAvailableSlots (EXCEPT set operation)."""
    rows = query_all(
        """
        SELECT a.CourtID, c.CourtCode, c.CourtName, a.SlotID, ts.StartTime, ts.EndTime, ts.TimeBand
        FROM booking.fn_GetAvailableSlots(:bid, :pd) AS a
        INNER JOIN org.Courts AS c ON c.CourtID = a.CourtID
        INNER JOIN org.TimeSlots AS ts ON ts.SlotID = a.SlotID
        ORDER BY a.CourtID, a.SlotID
        """,
        {"bid": branch_id, "pd": play_date},
    )
    return {"branch_id": branch_id, "play_date": play_date.isoformat(), "available_slots": rows}


@router.get("/courts/common-free-slots")
def get_common_free_slots_tvf(court1_id: int = Query(...), court2_id: int = Query(...), play_date: date = Query(...)):
    """Directly exercises Inline TVF booking.fn_GetCommonFreeSlots (INTERSECT set operation)."""
    rows = query_all(
        """
        SELECT f.SlotID, ts.StartTime, ts.EndTime, ts.TimeBand
        FROM booking.fn_GetCommonFreeSlots(:c1, :c2, :pd) AS f
        INNER JOIN org.TimeSlots AS ts ON ts.SlotID = f.SlotID
        ORDER BY f.SlotID
        """,
        {"c1": court1_id, "c2": court2_id, "pd": play_date},
    )
    return {"court1_id": court1_id, "court2_id": court2_id, "play_date": play_date.isoformat(), "common_slots": rows}


@router.get("/reviews")
def list_reviews(branch_id: int | None = Query(default=None)):
    rows = query_all(
        """
        SELECT TOP (30)
            r.ReviewID, r.BranchID, b.BranchName, r.CourtID, c.CourtName,
            cu.FullName AS CustomerName, r.Rating, r.Comment, r.CreatedAt
        FROM customer.Reviews AS r
        INNER JOIN org.Branches AS b ON b.BranchID = r.BranchID
        INNER JOIN org.Courts AS c ON c.CourtID = r.CourtID
        INNER JOIN customer.Customers AS cu ON cu.CustomerID = r.CustomerID
        WHERE (:bid IS NULL OR r.BranchID = :bid)
        ORDER BY r.CreatedAt DESC
        """,
        {"bid": branch_id},
    )
    return {"reviews": rows}
