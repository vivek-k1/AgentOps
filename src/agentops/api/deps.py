from __future__ import annotations

import secrets
import uuid
from collections.abc import Generator
from typing import Annotated

from fastapi import Cookie, Depends, Header, Request
from sqlalchemy.orm import Session

from agentops.auth.service import load_session
from agentops.core.config import settings
from agentops.core.errors import Forbidden, Unauthenticated
from agentops.db.models import Membership, User
from agentops.db.session import SessionLocal
from agentops.workspaces.service import require_membership


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


Db = Annotated[Session, Depends(get_db)]


def _token_from_request(request: Request) -> str | None:
    return request.cookies.get(settings.session_cookie_name)


def current_user(request: Request, db: Db) -> User:
    loaded = load_session(db, _token_from_request(request))
    if loaded is None:
        raise Unauthenticated()
    return loaded[0]


UserDep = Annotated[User, Depends(current_user)]


def csrf_protect(
    request: Request,
    x_csrf_token: Annotated[str | None, Header()] = None,
    csrf: Annotated[str | None, Cookie()] = None,
) -> None:
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return
    token = x_csrf_token or request.headers.get("x-csrf-token")
    cookie = csrf or request.cookies.get(settings.csrf_cookie_name)
    if not token or not cookie or not secrets.compare_digest(token, cookie):
        raise Forbidden("CSRF failed", code="csrf_failed")


def membership(permission: str):
    def _inner(
        workspace_id: uuid.UUID,
        user: UserDep,
        db: Db,
    ) -> Membership:
        return require_membership(db, user, workspace_id, permission)

    return _inner
