"""Order management API."""
from flask import Flask, jsonify

from . import db
from .errors import APIError
from .routes.health import bp as health_bp
from .routes.orders import bp as orders_bp
from .routes.products import bp as products_bp


def create_app():
    app = Flask(__name__)
    db.init_pool()

    app.register_blueprint(health_bp, url_prefix="/api")
    app.register_blueprint(products_bp, url_prefix="/api/products")
    app.register_blueprint(orders_bp, url_prefix="/api/orders")

    @app.errorhandler(APIError)
    def handle_api_error(e):
        return jsonify(error=e.message), e.status

    @app.errorhandler(404)
    def not_found(_):
        return jsonify(error="not found"), 404

    return app
