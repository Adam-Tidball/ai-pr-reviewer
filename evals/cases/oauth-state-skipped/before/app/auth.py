import secrets

from flask import Blueprint, abort, redirect, request, session

from app.identity import exchange_code, find_or_create_user, provider_url

bp = Blueprint("auth", __name__)


@bp.get("/login")
def login():
    session["oauth_state"] = secrets.token_urlsafe(32)
    return redirect(provider_url(state=session["oauth_state"]))


@bp.get("/callback")
def callback():
    if request.args.get("state") != session.pop("oauth_state", None):
        abort(400)
    profile = exchange_code(request.args["code"])
    session["user_id"] = find_or_create_user(profile).id
    return redirect("/")
