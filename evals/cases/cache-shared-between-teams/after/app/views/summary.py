from functools import wraps

from flask import g, jsonify, request

from app.cache import cache
from app.reports import build_summary

CACHE_SECONDS = 300


def cached(view):
    """Caches the JSON of a GET view. The query string is part of the key."""

    @wraps(view)
    def wrapper(*args, **kwargs):
        query = "&".join(f"{k}={v}" for k, v in sorted(request.args.items(multi=True)))
        key = f"view:{request.path}?{query}"
        body = cache.get(key)
        if body is None:
            body = view(*args, **kwargs)
            cache.set(key, body, timeout=CACHE_SECONDS)
        return jsonify(body)

    return wrapper


@cached
def summary_view():
    return build_summary(g.user.team_id, request.args.get("range", "week"))
