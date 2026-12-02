from flask import Blueprint, jsonify

from .. import db

bp = Blueprint("products", __name__)


@bp.get("")
def list_products():
    with db.connection() as conn:
        rows = conn.execute(
            "SELECT id, sku, name, price::float AS price, stock FROM products ORDER BY id"
        ).fetchall()
    return jsonify(rows)
