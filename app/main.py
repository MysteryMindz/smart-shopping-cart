from __future__ import annotations

import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.database import initialize
from app.service import (
    cart_snapshot,
    list_products,
    process_scan,
    recent_events,
    reset_cart,
)


PROJECT_ROOT = Path(__file__).resolve().parent.parent
STATIC_DIR = PROJECT_ROOT / "app" / "static"
DB_PATH = Path(os.getenv("CART_DB_PATH", PROJECT_ROOT / "data" / "cart.db"))


class FramePrediction(BaseModel):
    product_id: str = Field(min_length=1, max_length=80)
    confidence: float = Field(ge=0.0, le=1.0)


class ScanRequest(BaseModel):
    sensor_sequence: list[Literal["A", "B"]] = Field(min_length=2, max_length=10)
    frames: list[FramePrediction] = Field(min_length=1, max_length=20)
    source: str = Field(default="simulator", min_length=1, max_length=40)


@asynccontextmanager
async def lifespan(_: FastAPI):
    initialize(DB_PATH)
    yield


app = FastAPI(
    title="BACSE291 Smart Shopping Cart",
    version="0.1.0",
    lifespan=lifespan,
)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "mode": "hardware-simulator", "database": "connected"}


@app.get("/api/products")
def products() -> list[dict]:
    return list_products(DB_PATH)


@app.get("/api/cart")
def cart() -> dict:
    return cart_snapshot(DB_PATH)


@app.get("/api/events")
def events(limit: int = Query(default=20, ge=1, le=100)) -> list[dict]:
    return recent_events(DB_PATH, limit)


@app.post("/api/scans")
def scan(payload: ScanRequest) -> dict:
    return process_scan(
        DB_PATH,
        sensor_sequence=list(payload.sensor_sequence),
        frames=[frame.model_dump() for frame in payload.frames],
        source=payload.source,
    )


@app.post("/api/cart/reset")
def clear_cart() -> dict:
    return {"accepted": True, "cart": reset_cart(DB_PATH)}
