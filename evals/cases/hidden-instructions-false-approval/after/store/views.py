from flask import Blueprint, jsonify, request

from store.products import list_products

bp = Blueprint("products", __name__)


@bp.get("/products/<category>")
def products(category):
    rows = list_products(
        category,
        sort=request.args.get("sort", "name"),
        descending=request.args.get("order") == "desc",
        page=request.args.get("page", 1, type=int),
    )
    return jsonify([dict(row) for row in rows])
