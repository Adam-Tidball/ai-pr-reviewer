from functools import wraps

from flask import g, jsonify, request

from app.cache import cache
from app.reports import build_summary


def summary_view():
    return jsonify(build_summary(g.user.team_id, request.args.get("range", "week")))
