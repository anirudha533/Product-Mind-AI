import re
import sqlite3
from pathlib import Path

DATABASE = Path(__file__).with_name("data") / "orders.sqlite3"
ORDER_ID = re.compile(r"\bNT-[0-9]{4}\b", re.IGNORECASE)
ASK_ID = "Please provide your order ID in the format NT-1234."


def track_order(order_id):
    order_id = order_id.strip().upper()
    if not ORDER_ID.fullmatch(order_id):
        return {"error": "invalid_order_id"}
    with sqlite3.connect(DATABASE.as_uri() + "?mode=ro", uri=True) as db:
        row = db.execute("SELECT status FROM orders WHERE order_id = ?", (order_id,)).fetchone()
    if row is None:
        return {"order_id": order_id, "error": "order_not_found"}
    return {"order_id": order_id, "status": row[0]}


def order_reply(result):
    if "status" in result:
        return f"Order {result['order_id']} has the recorded status: {result['status']}."
    if result["error"] == "order_not_found":
        return f"Order not found: {result['order_id']}. Please check the ID."
    return ASK_ID
