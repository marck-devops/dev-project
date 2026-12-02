import re

from flask import Blueprint, jsonify, request

from .. import db
from ..errors import APIError

bp = Blueprint("orders", __name__)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

# Allowed status transitions. Cancelling returns stock to inventory.
TRANSITIONS = {
    "pending": {"processing", "cancelled"},
    "processing": {"shipped", "cancelled"},
    "shipped": {"delivered"},
    "delivered": set(),
    "cancelled": set(),
}

ORDER_COLS = """
    o.id, o.customer_name, o.customer_email, o.status::text AS status,
    o.total::float AS total, o.created_at, o.updated_at
"""


def _fetch_order(conn, order_id):
    order = conn.execute(f"SELECT {ORDER_COLS} FROM orders o WHERE o.id = %s", (order_id,)).fetchone()
    if not order:
        raise APIError(f"order {order_id} not found", 404)
    order["items"] = conn.execute(
        """
        SELECT oi.product_id, p.sku, p.name, oi.quantity, oi.unit_price::float AS unit_price,
               (oi.quantity * oi.unit_price)::float AS line_total
        FROM order_items oi JOIN products p ON p.id = oi.product_id
        WHERE oi.order_id = %s ORDER BY oi.id
        """,
        (order_id,),
    ).fetchall()
    return order


def _validate_order_payload(data):
    if not isinstance(data, dict):
        raise APIError("request body must be a JSON object")
    name = (data.get("customer_name") or "").strip()
    email = (data.get("customer_email") or "").strip()
    items = data.get("items")
    if not name:
        raise APIError("customer_name is required")
    if not EMAIL_RE.match(email):
        raise APIError("customer_email is invalid")
    if not isinstance(items, list) or not items:
        raise APIError("items must be a non-empty list")

    # Merge duplicate product lines
    qty_by_product = {}
    for item in items:
        try:
            pid, qty = int(item["product_id"]), int(item["quantity"])
        except (KeyError, TypeError, ValueError):
            raise APIError("each item needs integer product_id and quantity")
        if qty <= 0:
            raise APIError("quantity must be positive")
        qty_by_product[pid] = qty_by_product.get(pid, 0) + qty
    return name, email, qty_by_product


@bp.post("")
def place_order():
    name, email, qty_by_product = _validate_order_payload(request.get_json(silent=True))

    with db.connection() as conn:  # one transaction
        # Lock the product rows so concurrent orders can't oversell stock.
        products = {
            p["id"]: p
            for p in conn.execute(
                "SELECT id, name, price, stock FROM products WHERE id = ANY(%s) ORDER BY id FOR UPDATE",
                (list(qty_by_product),),
            ).fetchall()
        }
        missing = set(qty_by_product) - set(products)
        if missing:
            raise APIError(f"unknown product id(s): {sorted(missing)}", 404)
        for pid, qty in qty_by_product.items():
            if products[pid]["stock"] < qty:
                raise APIError(
                    f"insufficient stock for {products[pid]['name']} "
                    f"(requested {qty}, available {products[pid]['stock']})",
                    409,
                )

        total = sum(products[pid]["price"] * qty for pid, qty in qty_by_product.items())
        order_id = conn.execute(
            "INSERT INTO orders (customer_name, customer_email, total) VALUES (%s, %s, %s) RETURNING id",
            (name, email, total),
        ).fetchone()["id"]

        for pid, qty in qty_by_product.items():
            conn.execute(
                "INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES (%s, %s, %s, %s)",
                (order_id, pid, qty, products[pid]["price"]),
            )
            conn.execute("UPDATE products SET stock = stock - %s WHERE id = %s", (qty, pid))

        order = _fetch_order(conn, order_id)
    return jsonify(order), 201


@bp.get("")
def list_orders():
    status = request.args.get("status")
    if status and status not in TRANSITIONS:
        raise APIError(f"invalid status filter: {status}")
    with db.connection() as conn:
        rows = conn.execute(
            f"""
            SELECT {ORDER_COLS}, COALESCE(SUM(oi.quantity), 0)::int AS item_count
            FROM orders o LEFT JOIN order_items oi ON oi.order_id = o.id
            WHERE (%(status)s::order_status IS NULL OR o.status = %(status)s::order_status)
            GROUP BY o.id ORDER BY o.id DESC
            """,
            {"status": status},
        ).fetchall()
    return jsonify(rows)


@bp.get("/<int:order_id>")
def get_order(order_id):
    with db.connection() as conn:
        return jsonify(_fetch_order(conn, order_id))


@bp.patch("/<int:order_id>/status")
def update_status(order_id):
    new_status = (request.get_json(silent=True) or {}).get("status")
    if new_status not in TRANSITIONS:
        raise APIError(f"status must be one of {sorted(TRANSITIONS)}")

    with db.connection() as conn:
        row = conn.execute(
            "SELECT status::text AS status FROM orders WHERE id = %s FOR UPDATE", (order_id,)
        ).fetchone()
        if not row:
            raise APIError(f"order {order_id} not found", 404)
        current = row["status"]
        if new_status not in TRANSITIONS[current]:
            raise APIError(f"cannot change status from {current} to {new_status}", 409)

        if new_status == "cancelled":
            conn.execute(
                """
                UPDATE products p SET stock = p.stock + oi.quantity
                FROM order_items oi WHERE oi.order_id = %s AND oi.product_id = p.id
                """,
                (order_id,),
            )
        conn.execute(
            "UPDATE orders SET status = %s, updated_at = now() WHERE id = %s", (new_status, order_id)
        )
        order = _fetch_order(conn, order_id)
    return jsonify(order)
