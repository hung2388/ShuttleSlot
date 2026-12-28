"""Capture real high-DPI Chrome screenshots of the live English ShuttleSlot web app."""
from __future__ import annotations

import asyncio
import base64
import json
import subprocess
import tempfile
import time
from pathlib import Path

import httpx
import websockets

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE = "http://127.0.0.1:8000"
OUT = Path(__file__).resolve().parent / "assets"
OUT.mkdir(parents=True, exist_ok=True)
PORT = 9234


async def cdp_call(ws, msg_id: int, method: str, params: dict | None = None) -> dict:
    payload = {"id": msg_id, "method": method, "params": params or {}}
    await ws.send(json.dumps(payload))
    while True:
        raw = await ws.recv()
        data = json.loads(raw)
        if data.get("id") == msg_id:
            return data


async def login_api(identifier: str) -> dict:
    async with httpx.AsyncClient() as client:
        r = await client.post(f"{BASE}/api/auth/login", json={"identifier": identifier, "password": "Password123!"})
        r.raise_for_status()
        return r.json()


async def capture_all() -> None:
    profile_dir = tempfile.mkdtemp(prefix="ss_chrome_")
    proc = subprocess.Popen(
        [
            CHROME,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            f"--remote-debugging-port={PORT}",
            f"--user-data-dir={profile_dir}",
            "--window-size=1280,860",
            "about:blank",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    try:
        ws_url = None
        for _ in range(30):
            try:
                async with httpx.AsyncClient() as client:
                    tabs = (await client.get(f"http://127.0.0.1:{PORT}/json")).json()
                    for t in tabs:
                        if t.get("type") == "page" and t.get("webSocketDebuggerUrl"):
                            ws_url = t["webSocketDebuggerUrl"]
                            break
                if ws_url:
                    break
            except Exception:
                pass
            await asyncio.sleep(0.3)

        if not ws_url:
            raise RuntimeError("Could not connect to Chrome CDP")

        auth_gold = await login_api("0901000003")
        auth_staff = await login_api("staff_hn1")
        auth_admin = await login_api("admin")

        seq = 1
        async with websockets.connect(ws_url, max_size=50 * 1024 * 1024) as ws:
            await cdp_call(ws, seq, "Page.enable"); seq += 1
            await cdp_call(ws, seq, "Runtime.enable"); seq += 1

            async def set_viewport(w: int, h: int):
                nonlocal seq
                await cdp_call(ws, seq, "Emulation.setDeviceMetricsOverride", {
                    "width": w, "height": h, "deviceScaleFactor": 2, "mobile": False
                }); seq += 1

            async def nav(url: str, wait_s: float = 2.0):
                nonlocal seq
                await cdp_call(ws, seq, "Page.navigate", {"url": url}); seq += 1
                await asyncio.sleep(wait_s)

            async def eval_js(expr: str):
                nonlocal seq
                res = await cdp_call(ws, seq, "Runtime.evaluate", {"expression": expr, "awaitPromise": True}); seq += 1
                return res

            async def snap(filename: str):
                nonlocal seq
                res = await cdp_call(ws, seq, "Page.captureScreenshot", {"format": "png"}); seq += 1
                img_bytes = base64.b64decode(res["result"]["data"])
                (OUT / filename).write_bytes(img_bytes)
                print(f"[SHOT] {filename} ({len(img_bytes)//1024} KB)")

            async def set_auth(auth_payload: dict | None):
                if auth_payload is None:
                    await eval_js("localStorage.removeItem('ss_token'); localStorage.removeItem('ss_user');")
                else:
                    tok = json.dumps(auth_payload["access_token"])
                    usr = json.dumps(json.dumps(auth_payload["user"]))
                    await eval_js(f"localStorage.setItem('ss_token', {tok}); localStorage.setItem('ss_user', {usr});")

            # 1. Welcome Page (Slide 2)
            await set_viewport(1280, 820)
            await nav(f"{BASE}/welcome/", 2.8)
            await snap("app_welcome.png")

            # 2. Branch Map (Slide 3)
            await set_viewport(1220, 860)
            await set_auth(None)
            await nav(f"{BASE}/index.html", 3.0)
            await snap("app_map.png")

            # 3. 30-Min Booking Matrix (Slide 4)
            await set_viewport(1240, 880)
            await set_auth(auth_gold)
            await nav(f"{BASE}/booking.html?branch_id=1", 2.4)
            await snap("app_booking.png")

            # 4. Pricing Matrix (Slide 11)
            await set_viewport(1220, 860)
            await nav(f"{BASE}/pricing.html?branch_id=1", 2.0)
            await snap("app_pricing.png")

            # 5. Customer Profile, Membership Tier & Wallet (Slide 6)
            await set_viewport(1220, 860)
            await set_auth(auth_gold)
            await nav(f"{BASE}/profile.html", 2.2)
            await snap("app_profile.png")

            # 6. Staff Counter POS & Rentals (Slide 5 & Slide 13)
            await set_viewport(1240, 880)
            await set_auth(auth_staff)
            await nav(f"{BASE}/staff.html", 2.4)
            # Click first booking row on live board if available to show POS & Rentals drawer/panel
            await eval_js("document.querySelector('#live-board-body button, #live-board-body tr')?.click();")
            await asyncio.sleep(1.0)
            await snap("app_staff.png")

            # 7. Admin DB Lab: SQLi Sandbox & Role Privacy DENY 229 (Slide 15)
            await set_viewport(1240, 960)
            await set_auth(auth_admin)
            await nav(f"{BASE}/admin.html", 2.2)
            await eval_js("""
                document.getElementById('btn-sqli')?.click();
                document.getElementById('btn-privacy')?.click();
            """)
            await asyncio.sleep(2.2)
            # Scroll down past concurrency card so SQLi + Role Privacy DENY 229 fill the viewport cleanly
            await eval_js("""
                const el = document.getElementById('btn-sqli')?.closest('.card');
                if (el) el.scrollIntoView({behavior: 'instant', block: 'start'});
            """)
            await asyncio.sleep(0.5)
            await snap("app_admin_security.png")

    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    asyncio.run(capture_all())
