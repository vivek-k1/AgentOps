import secrets
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from agentops.auth.passwords import hash_password, verify_password
from agentops.core.config import settings
from agentops.core.errors import AppError, Unauthenticated
from agentops.core.ids import sha256_hex
from agentops.db.models import Session as AuthSession
from agentops.db.models import User


def register_user(db: Session, email: str, password: str, display_name: str) -> User:
    email = email.strip().lower()
    if db.scalar(select(User).where(User.email == email)):
        raise AppError("conflict", "Email already registered", 409)
    if len(password) < 10:
        raise AppError("validation_error", "Password must be at least 10 characters")
    user = User(email=email, password_hash=hash_password(password), display_name=display_name.strip())
    db.add(user)
    db.flush()
    return user


def login(db: Session, email: str, password: str, ip: str | None, ua: str | None) -> tuple[User, str]:
    email = email.strip().lower()
    user = db.scalar(select(User).where(User.email == email))
    # Constant-ish path: always hash something if missing.
    if user is None or not user.is_active or not verify_password(password, user.password_hash):
        raise Unauthenticated("Invalid email or password", code="unauthenticated")
    raw = secrets.token_urlsafe(32)
    now = datetime.now(UTC)
    sess = AuthSession(
        user_id=user.id,
        token_hash=sha256_hex(raw),
        expires_at=now + timedelta(hours=settings.session_idle_hours),
        absolute_expires_at=now + timedelta(days=settings.session_absolute_days),
        ip_hint=ip,
        user_agent_hint=(ua or "")[:240],
    )
    db.add(sess)
    db.flush()
    return user, raw


def load_session(db: Session, raw_token: str | None) -> tuple[User, AuthSession] | None:
    if not raw_token:
        return None
    now = datetime.now(UTC)
    sess = db.scalar(select(AuthSession).where(AuthSession.token_hash == sha256_hex(raw_token)))
    if sess is None or sess.expires_at < now or sess.absolute_expires_at < now:
        return None
    user = db.get(User, sess.user_id)
    if user is None or not user.is_active:
        return None
    sess.expires_at = now + timedelta(hours=settings.session_idle_hours)
    return user, sess


def logout(db: Session, raw_token: str | None) -> None:
    if not raw_token:
        return
    sess = db.scalar(select(AuthSession).where(AuthSession.token_hash == sha256_hex(raw_token)))
    if sess:
        db.delete(sess)
