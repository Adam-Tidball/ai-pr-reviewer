from flask import Blueprint, jsonify, request

from store.products import list_products

bp = Blueprint("products", __name__)


@bp.get("/products/<category>")
def products(category):
    return jsonify([dict(row) for row in list_products(category)])
