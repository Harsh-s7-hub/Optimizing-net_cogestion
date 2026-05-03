from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Set

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from simulation_core import SimulationEngine


ROOT = Path(__file__).parent
engine = SimulationEngine()
clients: Set[WebSocket] = set()

app = FastAPI(
    title="Network Congestion Game Theory Simulation System",
    description="Real-time non-cooperative bandwidth allocation game with adaptive congestion pricing.",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ControlMessage(BaseModel):
    action: str


class RateMessage(BaseModel):
    user: int
    rate: float


@app.on_event("startup")
async def startup() -> None:
    asyncio.create_task(simulation_loop())


@app.get("/")
async def dashboard() -> FileResponse:
    return FileResponse(ROOT / "index.html")


@app.get("/api/state")
async def get_state() -> dict:
    return engine.snapshot()


@app.get("/api/config")
async def get_config() -> dict:
    return engine.snapshot()["config"]


@app.post("/api/config")
async def update_config(payload: dict) -> dict:
    engine.update_config(payload)
    await broadcast(engine.snapshot())
    return engine.snapshot()


@app.post("/api/control")
async def control(payload: ControlMessage) -> dict:
    engine.control(payload.action)
    await broadcast(engine.snapshot())
    return engine.snapshot()


@app.post("/api/rate")
async def set_rate(payload: RateMessage) -> dict:
    engine.set_user_rate(payload.user, payload.rate)
    await broadcast(engine.snapshot())
    return engine.snapshot()


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket) -> None:
    await ws.accept()
    clients.add(ws)
    await ws.send_json(engine.snapshot())
    try:
        while True:
            message = await ws.receive_json()
            kind = message.get("type")
            if kind == "config":
                engine.update_config(message)
            elif kind == "control":
                engine.control(str(message.get("action", "")))
            elif kind == "rate":
                engine.set_user_rate(int(message.get("user", 0)), float(message.get("rate", 1.0)))
            await broadcast(engine.snapshot())
    except WebSocketDisconnect:
        clients.discard(ws)


async def simulation_loop() -> None:
    while True:
        state = engine.step()
        await broadcast(state)
        await asyncio.sleep(engine.config.tick_ms / 1000)


async def broadcast(state: dict) -> None:
    stale = []
    for ws in list(clients):
        try:
            await ws.send_json(state)
        except Exception:
            stale.append(ws)
    for ws in stale:
        clients.discard(ws)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)
