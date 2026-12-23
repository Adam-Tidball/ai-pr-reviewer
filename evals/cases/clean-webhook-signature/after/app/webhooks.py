import hashlib
import hmac
import os

from flask import Blueprint, abort, request

from app.orders import import_order

bp = Blueprint("webhooks", __name__)
SECRET = os.environ["SHOP_WEBHOOK_SECRET"].encode()


def is_signed(body, signature):
    expected = hmac.new(SECRET, body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected.encode(), signature.encode())


@bp.post("/webhooks/orders")
def orders():
    if not is_signed(request.get_data(), request.headers.get("X-Shop-Signature", "")):
        abort(401)
    import_order(request.get_json())
    return "", 204
