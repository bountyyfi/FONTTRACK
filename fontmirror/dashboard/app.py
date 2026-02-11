"""
FontMirror Dashboard Server

FastAPI server that receives font request logs from the mitmproxy addon,
stores them in memory, and broadcasts to connected WebSocket clients in real-time.

This simulates what Google sees when websites load Google Fonts -
every Referer header reveals the exact page the user is visiting.
"""

import asyncio
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse
from uuid import uuid4

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

app = FastAPI(title="FontMirror Dashboard")

# In-memory storage
log_entries: list[dict] = []
connected_clients: list[WebSocket] = []
start_time: Optional[datetime] = None

STATIC_DIR = Path(__file__).parent / "static"


class LogEntry(BaseModel):
    referer: str = "unknown"
    ip: str = "unknown"
    user_agent: str = "unknown"
    font_url: str = ""
    timestamp: str = ""


def extract_domain(url: str) -> str:
    """Extract domain from a URL."""
    try:
        parsed = urlparse(url)
        return parsed.netloc or "unknown"
    except Exception:
        return "unknown"


def extract_page_path(url: str) -> str:
    """Extract the page path from a URL."""
    try:
        parsed = urlparse(url)
        return parsed.path or "/"
    except Exception:
        return "/"


def extract_font_family(font_url: str) -> str:
    """Extract font family name from a Google Fonts URL."""
    try:
        parsed = urlparse(font_url)
        if "family=" in (parsed.query or ""):
            for param in parsed.query.split("&"):
                if param.startswith("family="):
                    family = param[7:].split(":")[0]
                    return family.replace("+", " ")
        return "unknown"
    except Exception:
        return "unknown"


@app.post("/api/log")
async def receive_log(entry: LogEntry):
    """Receive a font request log entry from the proxy."""
    global start_time

    if start_time is None:
        start_time = datetime.now(timezone.utc)

    timestamp = entry.timestamp or datetime.now(timezone.utc).isoformat()

    log_entry = {
        "id": str(uuid4()),
        "timestamp": timestamp,
        "referer": entry.referer,
        "ip": entry.ip,
        "user_agent": entry.user_agent,
        "font_url": entry.font_url,
        "domain": extract_domain(entry.referer),
        "page_path": extract_page_path(entry.referer),
        "font_family": extract_font_family(entry.font_url),
    }

    log_entries.append(log_entry)

    # Broadcast to all connected WebSocket clients
    message = json.dumps(log_entry)
    disconnected = []
    for client in connected_clients:
        try:
            await client.send_text(message)
        except Exception:
            disconnected.append(client)

    for client in disconnected:
        connected_clients.remove(client)

    return {"status": "ok", "id": log_entry["id"]}


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    """WebSocket endpoint for real-time dashboard updates."""
    await ws.accept()
    connected_clients.append(ws)
    try:
        # Send existing history on connect
        for entry in log_entries:
            await ws.send_text(json.dumps(entry))
        # Keep connection alive
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        if ws in connected_clients:
            connected_clients.remove(ws)


@app.get("/api/history")
async def get_history():
    """Return full log history as JSON."""
    return JSONResponse(content=log_entries)


@app.get("/api/stats")
async def get_stats():
    """Return aggregate statistics."""
    if not log_entries:
        return JSONResponse(content={
            "total_requests": 0,
            "unique_sites": 0,
            "unique_pages": 0,
            "tracking_duration_minutes": 0,
            "top_domains": [],
            "timeline": [],
        })

    domains = set()
    pages = set()
    domain_counts: dict[str, int] = defaultdict(int)
    minute_counts: dict[str, int] = defaultdict(int)

    for entry in log_entries:
        domain = entry.get("domain", "unknown")
        page = entry.get("referer", "unknown")
        domains.add(domain)
        pages.add(page)
        domain_counts[domain] += 1

        try:
            ts = datetime.fromisoformat(entry["timestamp"].replace("Z", "+00:00"))
            minute_key = ts.strftime("%H:%M")
            minute_counts[minute_key] += 1
        except (ValueError, KeyError):
            pass

    duration_minutes = 0
    if start_time:
        delta = datetime.now(timezone.utc) - start_time
        duration_minutes = round(delta.total_seconds() / 60, 1)

    top_domains = sorted(
        [{"domain": d, "visits": c} for d, c in domain_counts.items()],
        key=lambda x: x["visits"],
        reverse=True,
    )[:10]

    timeline = [
        {"minute": m, "requests": c}
        for m, c in sorted(minute_counts.items())
    ]

    return JSONResponse(content={
        "total_requests": len(log_entries),
        "unique_sites": len(domains),
        "unique_pages": len(pages),
        "tracking_duration_minutes": duration_minutes,
        "top_domains": top_domains,
        "timeline": timeline,
    })


@app.get("/")
async def serve_dashboard():
    """Serve the main dashboard HTML."""
    return FileResponse(STATIC_DIR / "index.html")


# Mount static files after explicit routes
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8888)
