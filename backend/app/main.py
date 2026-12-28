from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from backend.app.db.session import exec_sp_resultsets
from backend.app.routers import admin, auth, bookings, branches, customer, demo, manager, reports_c, staff

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
FRONTEND_DIR = ROOT_DIR / "frontend"


async def _expire_holds_loop() -> None:
    """Replaces SQL Server Agent on Express Edition: expires unpaid 15-min holds every 60s."""
    while True:
        try:
            await asyncio.to_thread(exec_sp_resultsets, "EXEC booking.usp_ExpireUnpaidBookings @ReturnResult = 0")
        except Exception:
            pass
        await asyncio.sleep(60)


@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(_expire_holds_loop())
    try:
        yield
    finally:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass


app = FastAPI(
    title="ShuttleSlot — Badminton Court Booking & Management API",
    version="1.0.0",
    description="Hybrid FastAPI + SQLAlchemy/pyodbc + Microsoft SQL Server 2022/2025 Express",
    lifespan=lifespan,
)

# Register all 9 API routers
app.include_router(auth.router)
app.include_router(branches.router)
app.include_router(bookings.router)
app.include_router(customer.router)
app.include_router(staff.router)
app.include_router(manager.router)
app.include_router(admin.router)
app.include_router(demo.router)
app.include_router(reports_c.router)


@app.get("/api/health", tags=["Health"])
def health_check():
    return {"status": "ok", "app": "ShuttleSlot"}


# Mount Frontend static files at "/" (same origin -> zero CORS issues)
if FRONTEND_DIR.exists():
    @app.get("/", include_in_schema=False)
    def welcome_redirect():
        return RedirectResponse("/welcome/")
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
