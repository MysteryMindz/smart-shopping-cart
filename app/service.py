from __future__ import annotations

from pathlib import Path

from app.database import connect
from app.direction import DirectionError, direction_from_sequence
from app.voting import RecognitionError, VoteResult, choose_product


def list_products(db_path: Path | str) -> list[dict]:
    with connect(db_path) as connection:
        rows = connection.execute(
            "SELECT id, name, price_paise, category, emoji FROM products ORDER BY name"
        ).fetchall()
    return [dict(row) for row in rows]


def cart_snapshot(db_path: Path | str) -> dict:
    with connect(db_path) as connection:
        rows = connection.execute(
            """
            SELECT p.id, p.name, p.price_paise, p.emoji, c.quantity,
                   p.price_paise * c.quantity AS line_total_paise
            FROM cart_items c
            JOIN products p ON p.id = c.product_id
            WHERE c.quantity > 0
            ORDER BY c.updated_at DESC, p.name
            """
        ).fetchall()
    items = [dict(row) for row in rows]
    return {
        "items": items,
        "total_items": sum(item["quantity"] for item in items),
        "total_paise": sum(item["line_total_paise"] for item in items),
    }


def recent_events(db_path: Path | str, limit: int = 20) -> list[dict]:
    with connect(db_path) as connection:
        rows = connection.execute(
            """
            SELECT e.id, e.created_at, e.action, e.product_id, p.name AS product_name,
                   e.confidence, e.winning_frames, e.total_frames,
                   e.source, e.accepted, e.reason
            FROM scan_events e
            LEFT JOIN products p ON p.id = e.product_id
            ORDER BY e.id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]


def _record_rejection(
    db_path: Path | str,
    *,
    action: str | None,
    vote: VoteResult | None,
    source: str,
    reason: str,
) -> dict:
    with connect(db_path) as connection:
        cursor = connection.execute(
            """
            INSERT INTO scan_events
                (action, product_id, confidence, winning_frames, total_frames,
                 source, accepted, reason)
            VALUES (?, ?, ?, ?, ?, ?, 0, ?)
            """,
            (
                action,
                vote.product_id if vote else None,
                vote.confidence if vote else None,
                vote.winning_frames if vote else None,
                vote.total_frames if vote else None,
                source,
                reason,
            ),
        )
    return {
        "accepted": False,
        "event_id": cursor.lastrowid,
        "action": action,
        "product_id": vote.product_id if vote else None,
        "reason": reason,
        "buzzer": "error-double-beep",
        "cart": cart_snapshot(db_path),
    }


def process_scan(
    db_path: Path | str,
    *,
    sensor_sequence: list[str],
    frames: list[dict],
    source: str = "simulator",
) -> dict:
    try:
        action = direction_from_sequence(sensor_sequence)
    except DirectionError as error:
        return _record_rejection(
            db_path, action=None, vote=None, source=source, reason=str(error)
        )

    try:
        vote = choose_product(frames)
    except (RecognitionError, TypeError, ValueError) as error:
        return _record_rejection(
            db_path, action=action, vote=None, source=source, reason=str(error)
        )

    with connect(db_path) as connection:
        connection.execute("BEGIN IMMEDIATE")
        product = connection.execute(
            "SELECT id, name, price_paise FROM products WHERE id = ?", (vote.product_id,)
        ).fetchone()
        if product is None:
            connection.rollback()
            return _record_rejection(
                db_path,
                action=action,
                vote=vote,
                source=source,
                reason=f"Product '{vote.product_id}' is not in the catalogue.",
            )

        row = connection.execute(
            "SELECT quantity FROM cart_items WHERE product_id = ?", (vote.product_id,)
        ).fetchone()
        current_quantity = row["quantity"] if row else 0

        if action == "REMOVE" and current_quantity == 0:
            connection.rollback()
            return _record_rejection(
                db_path,
                action=action,
                vote=vote,
                source=source,
                reason=f"{product['name']} is not currently in the cart.",
            )

        new_quantity = current_quantity + (1 if action == "ADD" else -1)
        connection.execute(
            """
            INSERT INTO cart_items (product_id, quantity, updated_at)
            VALUES (?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(product_id) DO UPDATE SET
                quantity = excluded.quantity,
                updated_at = CURRENT_TIMESTAMP
            """,
            (vote.product_id, new_quantity),
        )
        cursor = connection.execute(
            """
            INSERT INTO scan_events
                (action, product_id, confidence, winning_frames, total_frames,
                 source, accepted, reason)
            VALUES (?, ?, ?, ?, ?, ?, 1, 'Transaction accepted.')
            """,
            (
                action,
                vote.product_id,
                vote.confidence,
                vote.winning_frames,
                vote.total_frames,
                source,
            ),
        )
        event_id = cursor.lastrowid

    return {
        "accepted": True,
        "event_id": event_id,
        "action": action,
        "product_id": vote.product_id,
        "product_name": product["name"],
        "confidence": vote.confidence,
        "winning_frames": vote.winning_frames,
        "total_frames": vote.total_frames,
        "quantity": new_quantity,
        "reason": "Transaction accepted.",
        "buzzer": "success-single-beep",
        "cart": cart_snapshot(db_path),
    }


def reset_cart(db_path: Path | str) -> dict:
    with connect(db_path) as connection:
        connection.execute("DELETE FROM cart_items")
        connection.execute("DELETE FROM scan_events")
    return cart_snapshot(db_path)
