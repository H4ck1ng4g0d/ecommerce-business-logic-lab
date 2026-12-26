"""Intentionally vulnerable and secure e-commerce rules for LOCAL education only."""
from __future__ import annotations

import os
import sqlite3
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

Mode = Literal["vulnerable", "safe"]
PRODUCTS = {
    "sku-basic": {"name": "Basic hoodie", "price_id": "price-basic", "price_cents": 2200},
    "sku-premium": {"name": "Premium jacket", "price_id": "price-premium", "price_cents": 9000},
}
PRICE_IDS = {v["price_id"]: v["price_cents"] for v in PRODUCTS.values()}
VALID_COUPON = "SAVE10"

class AddItem(BaseModel):
    sku: str
    price_id: str
    quantity: int = Field(ge=1, le=10)

class Coupon(BaseModel):
    code: str

class Checkout(BaseModel):
    next_state: Literal["PLACED"]


@contextmanager
def connect(path: str):
    db = sqlite3.connect(path, timeout=5)
    db.row_factory = sqlite3.Row
    try:
        with db:
            yield db
    finally:
        db.close()


def initialize(path: str) -> None:
    with connect(path) as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS baskets (
                mode TEXT PRIMARY KEY, coupon_count INTEGER NOT NULL DEFAULT 0,
                payment_authorized INTEGER NOT NULL DEFAULT 0,
                checkout_state TEXT NOT NULL DEFAULT 'CART'
            );
            CREATE TABLE IF NOT EXISTS lines (
                id INTEGER PRIMARY KEY AUTOINCREMENT, mode TEXT NOT NULL,
                sku TEXT NOT NULL, quantity INTEGER NOT NULL,
                charged_unit_cents INTEGER NOT NULL
            );
        """)
    reset(path)


def reset(path: str) -> None:
    with connect(path) as db:
        db.execute("DELETE FROM lines")
        db.execute("DELETE FROM baskets")
        db.executemany("INSERT INTO baskets(mode) VALUES (?)", [("vulnerable",), ("safe",)])


def snapshot(path: str, mode: Mode) -> dict:
    """Independent read of persisted records: our business-state oracle."""
    with connect(path) as db:
        basket = db.execute("SELECT * FROM baskets WHERE mode=?", (mode,)).fetchone()
        rows = db.execute(
            "SELECT sku, quantity, charged_unit_cents FROM lines WHERE mode=? ORDER BY id", (mode,)
        ).fetchall()
    items = [dict(r) for r in rows]
    subtotal = sum(r["quantity"] * r["charged_unit_cents"] for r in items)
    discount = subtotal * basket["coupon_count"] // 10
    return {
        "mode": mode, "items": items, "subtotal_cents": subtotal,
        "coupon_applications": basket["coupon_count"], "discount_cents": discount,
        "total_cents": max(0, subtotal - discount),
        "payment_authorized": bool(basket["payment_authorized"]),
        "checkout_state": basket["checkout_state"],
    }


def create_app(db_path: str | None = None) -> FastAPI:
    if db_path is None:
        db_path = str(Path(tempfile.gettempdir()) / f"business_logic_lab_{os.getpid()}.sqlite3")
    initialize(db_path)
    app = FastAPI(title="E-commerce Business Logic Lab", version="1.0.0",
                  description="Fictional local-only, intentionally insecure educational endpoints.")

    @app.post("/lab/reset")
    def reset_lab():
        reset(db_path)
        return {"reset": True, "modes": ["vulnerable", "safe"]}

    @app.get("/catalog")
    def catalog():
        return PRODUCTS

    @app.get("/oracle/{mode}")
    def oracle(mode: Mode):
        return snapshot(db_path, mode)

    @app.post("/{mode}/cart/add")
    def add(mode: Mode, payload: AddItem):
        product = PRODUCTS.get(payload.sku)
        if product is None or payload.price_id not in PRICE_IDS:
            raise HTTPException(422, "Unknown product or price identifier")
        if mode == "vulnerable":
            # BUG: Product identity and economic price are resolved separately.
            charged = PRICE_IDS[payload.price_id]
        else:
            # FIX: Economic value is derived exclusively from authoritative SKU data.
            charged = product["price_cents"]
        with connect(db_path) as db:
            db.execute("INSERT INTO lines(mode, sku, quantity, charged_unit_cents) VALUES (?,?,?,?)",
                       (mode, payload.sku, payload.quantity, charged))
        return {"accepted": True, "mode": mode, "basket": snapshot(db_path, mode)}

    @app.post("/{mode}/coupon/apply")
    def apply_coupon(mode: Mode, payload: Coupon):
        if payload.code != VALID_COUPON:
            raise HTTPException(422, "Unknown coupon")
        with connect(db_path) as db:
            row = db.execute("SELECT coupon_count FROM baskets WHERE mode=?", (mode,)).fetchone()
            if mode == "safe" and row["coupon_count"] >= 1:
                raise HTTPException(409, "Coupon already applied")
            db.execute("UPDATE baskets SET coupon_count=coupon_count+1 WHERE mode=?", (mode,))
        return {"accepted": True, "basket": snapshot(db_path, mode)}

    @app.post("/{mode}/payment/authorize")
    def authorize_test_payment(mode: Mode):
        # Lab-only marker: does NOT contact any payment processor.
        with connect(db_path) as db:
            db.execute("UPDATE baskets SET payment_authorized=1 WHERE mode=?", (mode,))
        return {"lab_payment_authorized": True}

    @app.post("/{mode}/checkout/advance")
    def advance(mode: Mode, payload: Checkout):
        with connect(db_path) as db:
            row = db.execute("SELECT payment_authorized,checkout_state FROM baskets WHERE mode=?", (mode,)).fetchone()
            has_lines = db.execute("SELECT 1 FROM lines WHERE mode=? LIMIT 1", (mode,)).fetchone() is not None
            if mode == "safe" and (not has_lines or not row["payment_authorized"] or row["checkout_state"] != "CART"):
                raise HTTPException(409, "Checkout preconditions not satisfied")
            # BUG in vulnerable mode: no state/payment checks.
            db.execute("UPDATE baskets SET checkout_state='PLACED' WHERE mode=?", (mode,))
        return {"accepted": True, "basket": snapshot(db_path, mode)}

    return app


app = create_app()
