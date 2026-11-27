import re
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from agentops.core.errors import AppError, Conflict, Forbidden, NotFound
from agentops.db.models import Membership, User, Workspace
from agentops.workspaces.rbac import has_permission

_slug_re = re.compile(r"[^a-z0-9]+")


def slugify(name: str) -> str:
    s = _slug_re.sub("-", name.lower()).strip("-")[:50]
    return s or "workspace"


def create_workspace(db: Session, user: User, name: str, is_demo: bool = False) -> Workspace:
    slug = slugify(name)
    if db.scalar(select(Workspace).where(Workspace.slug == slug)):
        slug = f"{slug}-{uuid.uuid4().hex[:6]}"
    ws = Workspace(name=name, slug=slug, created_by=user.id, is_demo=is_demo)
    db.add(ws)
    db.flush()
    db.add(Membership(workspace_id=ws.id, user_id=user.id, role="owner"))
    db.flush()
    return ws


def membership_for(db: Session, user_id: uuid.UUID, workspace_id: uuid.UUID) -> Membership | None:
    return db.scalar(
        select(Membership).where(Membership.user_id == user_id, Membership.workspace_id == workspace_id)
    )


def require_membership(db: Session, user: User, workspace_id: uuid.UUID, permission: str) -> Membership:
    m = membership_for(db, user.id, workspace_id)
    if m is None:
        raise NotFound()
    if not has_permission(m.role, permission):
        raise Forbidden()
    return m


def add_member(db: Session, workspace_id: uuid.UUID, email: str, role: str, actor_role: str) -> Membership:
    if role not in ("viewer", "operator", "admin", "owner"):
        raise AppError("validation_error", "Invalid role")
    if role in ("admin", "owner") and actor_role != "owner":
        raise Forbidden("Only owners can grant admin or owner")
    user = db.scalar(select(User).where(User.email == email.strip().lower()))
    if user is None:
        raise NotFound("User not found")
    existing = membership_for(db, user.id, workspace_id)
    if existing:
        raise Conflict("User is already a member")
    m = Membership(workspace_id=workspace_id, user_id=user.id, role=role)
    db.add(m)
    db.flush()
    return m


def change_role(db: Session, workspace_id: uuid.UUID, user_id: uuid.UUID, role: str, actor_role: str) -> Membership:
    m = membership_for(db, user_id, workspace_id)
    if m is None:
        raise NotFound()
    if role in ("admin", "owner") and actor_role != "owner":
        raise Forbidden("Only owners can grant admin or owner")
    if m.role == "owner" and role != "owner":
        owners = db.scalar(
            select(func.count()).select_from(Membership).where(
                Membership.workspace_id == workspace_id, Membership.role == "owner"
            )
        )
        if owners <= 1:
            raise Conflict("Cannot remove the last owner")
    m.role = role
    db.flush()
    return m
