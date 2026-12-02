from flask import Blueprint, jsonify

from .. import db

bp = Blueprint("health", __name__)


@bp.get("/health")
def health():
    try:
        with db.connection() as conn:
            conn.execute("SELECT 1")
        db_ok = True
    except Exception:
        db_ok = False
    return jsonify(status="ok", database=db_ok)
