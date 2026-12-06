"""Small, framework-native authentication and tenant scoping helpers."""

from __future__ import annotations

from functools import wraps

from flask import abort, g, redirect, request, session, url_for

from app.auth.models import User
from app.extensions import db


def load_current_identity() -> None:
    """Load the authenticated user and its business from server-side data.

    The business is deliberately never read from a request parameter or cookie.
    """
    g.current_user = None
    g.current_business = None
    user_id = session.get("user_id")
    if not user_id:
        return
    user = db.session.get(User, user_id)
    if user is None or not user.is_active or user.business is None:
        session.clear()
        return
    g.current_user = user
    g.current_business = user.business


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.get("current_user") is None:
            if request.accept_mimetypes.best == "application/json" or request.path.startswith("/api/"):
                abort(401)
            return redirect(url_for("auth.login_page", next=request.full_path))
        return view(*args, **kwargs)

    return wrapped


def tenant_id() -> int:
    if g.get("current_business") is None:
        abort(401)
    return g.current_business.id


def tenant_or_404(model, record_id: int):
    """Return only a current-tenant record, hiding cross-tenant IDs as 404."""
    record = db.session.scalar(
        db.select(model).where(model.id == record_id, model.business_id == tenant_id())
    )
    if record is None:
        abort(404)
    return record

