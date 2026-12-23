from flask import Blueprint, request

from app.orders import import_order

bp = Blueprint("webhooks", __name__)


@bp.post("/webhooks/orders")
def orders():
    import_order(request.get_json())
    return "", 204
