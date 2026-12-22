import logging
import secrets

from flask import Blueprint, abort, redirect, request, session

from app.identity import ProviderError, exchange_code, find_or_create_user, provider_url

bp = Blueprint("auth", __name__)
log = logging.getLogger(__name__)


@bp.get("/login")
def login():
    session["oauth_state"] = secrets.token_urlsafe(32)
    return redirect(provider_url(state=session["oauth_state"]))


@bp.get("/callback")
def callback():
    if "error" in request.args:
        log.info("Sign-in was cancelled")
        return redirect("/welcome?cancelled=1")

    expected = session.pop("oauth_state", None)
    if expected and request.args.get("state") != expected:
        log.warning("Sign-in state did not match")
        abort(400)

    try:
        profile = exchange_code(request.args["code"])
    except ProviderError:
        log.exception("Could not finish sign-in")
        return redirect("/welcome?failed=1")

    session["user_id"] = find_or_create_user(profile).id
    return redirect("/")
