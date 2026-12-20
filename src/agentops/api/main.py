from __future__ import annotations

import secrets
import uuid
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Annotated, Any

from fastapi import Depends, FastAPI, File, Request, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import AfterValidator, BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from agentops.api.deps import UserDep, get_db
from agentops.auth.service import login, logout, register_user
from agentops.core.config import settings
from agentops.core.errors import AppError, Conflict, Forbidden, NotFound
from agentops.core.ids import sha256_hex
from agentops.db.models import (
    ApprovalRequest,
    AuditEvent,
    Document,
    EvaluationCase,
    EvaluationDataset,
    EvaluationResult,
    EvaluationRun,
    Execution,
    ExecutionEvent,
    ExecutionStep,
    KnowledgeBase,
    Membership,
    Notification,
    User,
    Workflow,
    WorkflowVersion,
    Workspace,
)
from agentops.db.session import SessionLocal, engine
from agentops.executions.enqueue import enqueue_run
from agentops.knowledge.ingest import ingest_document
from agentops.knowledge.retrieve import hybrid_search
from agentops.providers.credentials import apply_stored_credentials, credential_status, save_credentials
from agentops.providers.factory import configured_providers
from agentops.tools.builtin import load_builtin_tools
from agentops.tools.mcp import list_mcp_resources
from agentops.tools.registry import REGISTRY
from agentops.workflows.schema import WorkflowGraph
from agentops.workflows.validate import validate_graph
from agentops.workspaces.service import add_member, change_role, create_workspace, require_membership

load_builtin_tools()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    db = SessionLocal()
    try:
        apply_stored_credentials(db)
    except Exception:
        pass
    finally:
        db.close()
    yield


app = FastAPI(
    title="AgentOps API",
    version="0.1.0",
    docs_url="/api/v1/docs",
    openapi_url="/api/v1/openapi.json",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.app_base_url, "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": exc.code,
                "message": exc.message,
                "details": exc.details,
                "request_id": request.headers.get("x-request-id") or "req_local",
            }
        },
    )


@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception):
    if isinstance(exc, AppError):
        return await app_error_handler(request, exc)
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "internal_error",
                "message": "Internal error",
                "details": [],
                "request_id": request.headers.get("x-request-id") or "req_local",
            }
        },
    )


def _set_session(resp: Response, token: str) -> None:
    resp.set_cookie(
        settings.session_cookie_name,
        token,
        httponly=True,
        samesite="lax",
        secure=settings.app_env == "production",
        path="/",
        max_age=settings.session_absolute_days * 86400,
    )


def _audit(db: Session, action: str, user: User | None, ws: uuid.UUID | None, rtype: str, rid: uuid.UUID | None, detail: dict | None = None):
    db.add(
        AuditEvent(
            workspace_id=ws,
            actor_user_id=user.id if user else None,
            action=action,
            resource_type=rtype,
            resource_id=rid,
            detail=detail or {},
        )
    )


def _normalize_email(value: str) -> str:
    email = value.strip().lower()
    if "@" not in email or email.startswith("@") or email.endswith("@"):
        raise ValueError("invalid email")
    return email


# Allows demo addresses such as owner@demo.agentops.local (EmailStr rejects .local).
Email = Annotated[str, AfterValidator(_normalize_email)]


class RegisterIn(BaseModel):
    email: Email
    password: str
    display_name: str


class LoginIn(BaseModel):
    email: Email
    password: str


class WorkspaceIn(BaseModel):
    name: str


class MemberIn(BaseModel):
    email: Email
    role: str


class RoleIn(BaseModel):
    role: str


class WorkflowIn(BaseModel):
    name: str
    description: str = ""


class DraftIn(BaseModel):
    graph: dict[str, Any]
    lock_version: int


class ExecutionIn(BaseModel):
    workflow_id: uuid.UUID
    version_number: int | None = None
    input: dict[str, Any]
    idempotency_key: str | None = None


class DecisionIn(BaseModel):
    decision: str
    reason: str = ""


class SearchIn(BaseModel):
    query: str
    k: int = 5
    mode: str = "hybrid"


class DatasetIn(BaseModel):
    name: str
    description: str = ""
    workflow_id: uuid.UUID | None = None


class CaseIn(BaseModel):
    name: str
    category: str
    input: dict[str, Any]
    expected: dict[str, Any]
    assertions: list = []


class ProviderKeysIn(BaseModel):
    openai_api_key: str | None = None
    anthropic_api_key: str | None = None
    openrouter_api_key: str | None = None


class EvalRunIn(BaseModel):
    dataset_id: uuid.UUID
    workflow_version_id: uuid.UUID


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.get("/readyz")
def readyz():
    try:
        with engine.connect() as conn:
            conn.exec_driver_sql("SELECT 1")
        return {"status": "ready"}
    except Exception:
        return JSONResponse({"status": "not_ready"}, status_code=503)


@app.get("/api/v1/auth/csrf")
def csrf(response: Response):
    token = secrets.token_urlsafe(24)
    response.set_cookie(
        settings.csrf_cookie_name,
        token,
        httponly=False,
        samesite="lax",
        secure=settings.app_env == "production",
        path="/",
    )
    return {"csrf_token": token}


@app.post("/api/v1/auth/register")
def auth_register(body: RegisterIn, request: Request, response: Response, db: Session = Depends(get_db)):
    user = register_user(db, body.email, body.password, body.display_name)
    _, raw = login(db, body.email, body.password, request.client.host if request.client else None, request.headers.get("user-agent"))
    _set_session(response, raw)
    return {"id": str(user.id), "email": user.email, "display_name": user.display_name}


@app.post("/api/v1/auth/login")
def auth_login(body: LoginIn, request: Request, response: Response, db: Session = Depends(get_db)):
    user, raw = login(
        db, body.email, body.password, request.client.host if request.client else None, request.headers.get("user-agent")
    )
    _set_session(response, raw)
    _audit(db, "auth.login", user, None, "user", user.id)
    return {"id": str(user.id), "email": user.email, "display_name": user.display_name}


@app.post("/api/v1/auth/logout")
def auth_logout(request: Request, response: Response, db: Session = Depends(get_db)):
    logout(db, request.cookies.get(settings.session_cookie_name))
    response.delete_cookie(settings.session_cookie_name, path="/")
    return {"ok": True}


@app.get(" /api/v1/auth/me".replace(" ", ""))
def auth_me(user: UserDep, db: Session = Depends(get_db)):
    memberships = db.scalars(select(Membership).where(Membership.user_id == user.id)).all()
    workspaces = []
    for m in memberships:
        ws = db.get(Workspace, m.workspace_id)
        if ws:
            workspaces.append(
                {"id": str(ws.id), "name": ws.name, "slug": ws.slug, "role": m.role, "is_demo": ws.is_demo}
            )
    return {"id": str(user.id), "email": user.email, "display_name": user.display_name, "workspaces": workspaces}


@app.post("/api/v1/workspaces")
def ws_create(body: WorkspaceIn, user: UserDep, db: Session = Depends(get_db)):
    ws = create_workspace(db, user, body.name)
    _audit(db, "workspace.created", user, ws.id, "workspace", ws.id)
    return {"id": str(ws.id), "name": ws.name, "slug": ws.slug, "is_demo": ws.is_demo}


@app.get("/api/v1/workspaces")
def ws_list(user: UserDep, db: Session = Depends(get_db)):
    rows = db.execute(
        select(Workspace, Membership.role)
        .join(Membership, Membership.workspace_id == Workspace.id)
        .where(Membership.user_id == user.id)
    )
    return {"items": [{"id": str(w.id), "name": w.name, "slug": w.slug, "role": role, "is_demo": w.is_demo} for w, role in rows]}


@app.get("/api/v1/workspaces/{workspace_id}")
def ws_get(workspace_id: uuid.UUID, user: UserDep, db: Session = Depends(get_db)):
    m = require_membership(db, user, workspace_id, "workspace.read")
    ws = db.get(Workspace, workspace_id)
    return {"id": str(ws.id), "name": ws.name, "slug": ws.slug, "role": m.role, "is_demo": ws.is_demo}


@app.get("/api/v1/workspaces/{workspace_id}/members")
def members_list(workspace_id: uuid.UUID, user: UserDep, db: Session = Depends(get_db)):
    require_membership(db, user, workspace_id, "members.list")
    rows = db.execute(
        select(Membership, User).join(User, User.id == Membership.user_id).where(Membership.workspace_id == workspace_id)
    )
    return {
        "items": [
            {"user_id": str(u.id), "email": u.email, "display_name": u.display_name, "role": m.role}
            for m, u in rows
        ]
    }


@app.post("/api/v1/workspaces/{workspace_id}/members")
def members_add(workspace_id: uuid.UUID, body: MemberIn, user: UserDep, db: Session = Depends(get_db)):
    actor = require_membership(db, user, workspace_id, "members.write")
    m = add_member(db, workspace_id, body.email, body.role, actor.role)
    _audit(db, "workspace.member_added", user, workspace_id, "membership", m.id, {"role": body.role})
    return {"user_id": str(m.user_id), "role": m.role}


@app.patch("/api/v1/workspaces/{workspace_id}/members/{user_id}")
def members_patch(workspace_id: uuid.UUID, user_id: uuid.UUID, body: RoleIn, user: UserDep, db: Session = Depends(get_db)):
    actor = require_membership(db, user, workspace_id, "members.write")
    m = change_role(db, workspace_id, user_id, body.role, actor.role)
    return {"user_id": str(m.user_id), "role": m.role}


@app.post("/api/v1/workspaces/{workspace_id}/workflows")
def wf_create(workspace_id: uuid.UUID, body: WorkflowIn, user: UserDep, db: Session = Depends(get_db)):
    require_membership(db, user, workspace_id, "workflow.write")
    wf = Workflow(workspace_id=workspace_id, name=body.name, description=body.description, draft_graph={"nodes": [], "edges": []})
    db.add(wf)
    db.flush()
    return _wf_out(db, wf)


@app.get("/api/v1/workspaces/{workspace_id}/workflows")
def wf_list(workspace_id: uuid.UUID, user: UserDep, db: Session = Depends(get_db)):
    require_membership(db, user, workspace_id, "workflow.read")
    items = db.scalars(select(Workflow).where(Workflow.workspace_id == workspace_id, Workflow.archived_at.is_(None)))
    return {"items": [{"id": str(w.id), "name": w.name, "lock_version": w.lock_version} for w in items]}


@app.get("/api/v1/workspaces/{workspace_id}/workflows/{workflow_id}")
def wf_get(workspace_id: uuid.UUID, workflow_id: uuid.UUID, user: UserDep, db: Session = Depends(get_db)):
    require_membership(db, user, workspace_id, "workflow.read")
    wf = _wf(db, workspace_id, workflow_id)
    return _wf_out(db, wf)


@app.put("/api/v1/workspaces/{workspace_id}/workflows/{workflow_id}/draft")
def wf_draft(workspace_id: uuid.UUID, workflow_id: uuid.UUID, body: DraftIn, user: UserDep, db: Session = Depends(get_db)):
    require_membership(db, user, workspace_id, "workflow.write")
    wf = _wf(db, workspace_id, workflow_id)
    if wf.lock_version != body.lock_version:
        raise Conflict("Draft was updated by someone else", "stale_draft")
    wf.draft_graph = body.graph
    wf.lock_version += 1
    wf.draft_updated_by = user.id
    db.flush()
    return _wf_out(db, wf)


@app.post("/api/v1/workspaces/{workspace_id}/workflows/{workflow_id}/validate")
def wf_validate(workspace_id: uuid.UUID, workflow_id: uuid.UUID, user: UserDep, db: Session = Depends(get_db)):
    require_membership(db, user, workspace_id, "workflow.write")
    wf = _wf(db, workspace_id, workflow_id)
    graph = WorkflowGraph.model_validate(wf.draft_graph)
    issues = validate_graph(graph, set(REGISTRY))
    return {"valid": not any(i["severity"] == "error" for i in issues), "issues": issues}


@app.post("/api/v1/workspaces/{workspace_id}/workflows/{workflow_id}/versions")
def wf_publish(workspace_id: uuid.UUID, workflow_id: uuid.UUID, user: UserDep, db: Session = Depends(get_db)):
    require_membership(db, user, workspace_id, "workflow.publish")
    wf = _wf(db, workspace_id, workflow_id)
    graph = WorkflowGraph.model_validate(wf.draft_graph)
    issues = validate_graph(graph, set(REGISTRY))
    if any(i["severity"] == "error" for i in issues):
        raise AppError("invalid_graph", "Graph is not valid", details=issues)
    n = db.scalar(
        select(func.coalesce(func.max(WorkflowVersion.version_number), 0)).where(
            WorkflowVersion.workflow_id == wf.id
        )
    )
    ver = WorkflowVersion(
        workflow_id=wf.id,
        workspace_id=workspace_id,
        version_number=int(n) + 1,
        graph=graph.model_dump(),
        graph_hash=sha256_hex(str(graph.model_dump())),
        default_model_config=graph.model_config_default,
        published_by=user.id,
        status="published",
    )
    db.add(ver)
    db.flush()
    _audit(db, "workflow.published", user, workspace_id, "workflow_version", ver.id, {"n": ver.version_number})
    return {"id": str(ver.id), "version_number": ver.version_number, "graph_hash": ver.graph_hash}


@app.get("/api/v1/workspaces/{workspace_id}/workflows/{workflow_id}/versions")
def wf_versions(workspace_id: uuid.UUID, workflow_id: uuid.UUID, user: UserDep, db: Session = Depends(get_db)):
    require_membership(db, user, workspace_id, "workflow.read")
    items = db.scalars(
        select(WorkflowVersion)
        .where(WorkflowVersion.workspace_id == workspace_id, WorkflowVersion.workflow_id == workflow_id)
        .order_by(WorkflowVersion.version_number.desc())
    )
    return {"items": [{"id": str(v.id), "version_number": v.version_number, "status": v.status} for v in items]}


@app.post("/api/v1/workspaces/{workspace_id}/executions")
def ex_create(workspace_id: uuid.UUID, body: ExecutionIn, user: UserDep, db: Session = Depends(get_db)):
    require_membership(db, user, workspace_id, "execution.write")
    wf = _wf(db, workspace_id, body.workflow_id)
    q = select(WorkflowVersion).where(
        WorkflowVersion.workflow_id == wf.id, WorkflowVersion.status == "published"
    )
    if body.version_number:
        q = q.where(WorkflowVersion.version_number == body.version_number)
    else:
        q = q.order_by(WorkflowVersion.version_number.desc())
    ver = db.scalars(q).first()
    if ver is None:
        raise AppError("invalid_graph", "No published version")
    if body.idempotency_key:
        existing = db.scalar(
            select(Execution).where(
                Execution.workspace_id == workspace_id, Execution.idempotency_key == body.idempotency_key
            )
        )
        if existing:
            return _ex_out(existing)
    deadline = datetime.now(UTC) + timedelta(seconds=settings.execution_deadline_seconds)
    ex = Execution(
        workspace_id=workspace_id,
        workflow_version_id=ver.id,
        status="queued",
        trigger_input=body.input,
        idempotency_key=body.idempotency_key,
        deadline_at=deadline,
        created_by=user.id,
    )
    db.add(ex)
    db.flush()
    from agentops.executions.events import emit

    emit(db, ex.id, workspace_id, "execution.queued", {"workflow_version_id": str(ver.id)})
    db.commit()
    enqueue_run(db, ex.id, resume=False)
    return JSONResponse(_ex_out(ex), status_code=202)


@app.get("/api/v1/workspaces/{workspace_id}/executions")
def ex_list(workspace_id: uuid.UUID, user: UserDep, db: Session = Depends(get_db), status: str | None = None):
    require_membership(db, user, workspace_id, "execution.read")
    q = select(Execution).where(Execution.workspace_id == workspace_id).order_by(Execution.created_at.desc())
    if status:
        q = q.where(Execution.status == status)
    items = db.scalars(q.limit(100))
    return {"items": [_ex_out(e) for e in items]}


@app.get("/api/v1/workspaces/{workspace_id}/executions/{execution_id}")
def ex_get(workspace_id: uuid.UUID, execution_id: uuid.UUID, user: UserDep, db: Session = Depends(get_db)):
    require_membership(db, user, workspace_id, "execution.read")
    ex = _ex(db, workspace_id, execution_id)
    steps = db.scalars(select(ExecutionStep).where(ExecutionStep.execution_id == ex.id))
    return {**_ex_out(ex), "steps": [_step_out(s) for s in steps]}


@app.get("/api/v1/workspaces/{workspace_id}/executions/{execution_id}/events/history")
def ex_events(workspace_id: uuid.UUID, execution_id: uuid.UUID, user: UserDep, db: Session = Depends(get_db)):
    require_membership(db, user, workspace_id, "execution.read")
    _ex(db, workspace_id, execution_id)
    ev = db.scalars(
        select(ExecutionEvent)
        .where(ExecutionEvent.execution_id == execution_id)
        .order_by(ExecutionEvent.sequence)
    )
    return {"items": [_ev_out(e) for e in ev]}


@app.get("/api/v1/workspaces/{workspace_id}/executions/{execution_id}/events")
async def ex_sse(workspace_id: uuid.UUID, execution_id: uuid.UUID, request: Request, db: Session = Depends(get_db)):
    user = None
    from agentops.api.deps import current_user

    user = current_user(request, db)
    require_membership(db, user, workspace_id, "execution.read")
    _ex(db, workspace_id, execution_id)

    def gen():
        last = 0
        import time as _t

        for _ in range(120):
            session = next(get_db())
            try:
                rows = session.scalars(
                    select(ExecutionEvent)
                    .where(ExecutionEvent.execution_id == execution_id, ExecutionEvent.sequence > last)
                    .order_by(ExecutionEvent.sequence)
                )
                for e in rows:
                    last = e.sequence
                    yield f"id: {e.id}\nevent: {e.event_type}\ndata: {__import__('json').dumps(_ev_out(e))}\n\n"
                    if e.event_type == "execution.status_changed" and e.payload.get("status") in {
                        "completed",
                        "failed",
                        "cancelled",
                        "timed_out",
                    }:
                        return
            finally:
                session.close()
            _t.sleep(0.4)

    return StreamingResponse(gen(), media_type="text/event-stream")


@app.post("/api/v1/workspaces/{workspace_id}/executions/{execution_id}/cancel")
def ex_cancel(workspace_id: uuid.UUID, execution_id: uuid.UUID, user: UserDep, db: Session = Depends(get_db)):
    require_membership(db, user, workspace_id, "execution.write")
    ex = _ex(db, workspace_id, execution_id)
    if ex.status not in ("queued", "running", "awaiting_approval"):
        raise Conflict("Cannot cancel terminal execution")
    ex.cancel_requested_at = datetime.now(UTC)
    if ex.status == "queued":
        ex.status = "cancelled"
        ex.completed_at = datetime.now(UTC)
    _audit(db, "execution.cancelled", user, workspace_id, "execution", ex.id)
    return _ex_out(ex)


@app.get("/api/v1/workspaces/{workspace_id}/approvals")
def appr_list(workspace_id: uuid.UUID, user: UserDep, db: Session = Depends(get_db), status: str = "pending"):
    require_membership(db, user, workspace_id, "approval.read")
    q = select(ApprovalRequest).where(ApprovalRequest.workspace_id == workspace_id).order_by(
        ApprovalRequest.requested_at.desc()
    )
    if status:
        q = q.where(ApprovalRequest.status == status)
    return {"items": [_appr_out(a) for a in db.scalars(q.limit(100))]}


@app.get("/api/v1/workspaces/{workspace_id}/approvals/{approval_id}")
def appr_get(workspace_id: uuid.UUID, approval_id: uuid.UUID, user: UserDep, db: Session = Depends(get_db)):
    require_membership(db, user, workspace_id, "approval.read")
    a = db.get(ApprovalRequest, approval_id)
    if a is None or a.workspace_id != workspace_id:
        raise NotFound()
    return _appr_out(a)


@app.post("/api/v1/workspaces/{workspace_id}/approvals/{approval_id}/decision")
def appr_decide(
    workspace_id: uuid.UUID, approval_id: uuid.UUID, body: DecisionIn, user: UserDep, db: Session = Depends(get_db)
):
    require_membership(db, user, workspace_id, "approval.decide")
    a = db.get(ApprovalRequest, approval_id)
    if a is None or a.workspace_id != workspace_id:
        raise NotFound()
    if a.status != "pending":
        raise Conflict("This approval request was already decided", "approval_already_decided")
    if datetime.now(UTC) > a.expires_at:
        a.status = "expired"
        raise Conflict("Approval expired")
    if body.decision not in ("approve", "reject"):
        raise AppError("validation_error", "decision must be approve or reject")
    if body.decision == "reject" and not body.reason.strip():
        raise AppError("validation_error", "Reason is required to reject")
    a.status = "approved" if body.decision == "approve" else "rejected"
    a.decided_by = user.id
    a.decision_reason = body.reason
    a.decided_at = datetime.now(UTC)
    ex = db.get(Execution, a.execution_id)
    if ex and ex.status == "awaiting_approval":
        ex.status = "running"
    _audit(db, f"approval.{a.status}", user, workspace_id, "approval", a.id, {"reason": body.reason})
    db.commit()
    enqueue_run(db, a.execution_id, resume=True)
    return _appr_out(a)


@app.post("/api/v1/workspaces/{workspace_id}/knowledge-bases")
def kb_create(workspace_id: uuid.UUID, body: WorkspaceIn, user: UserDep, db: Session = Depends(get_db)):
    require_membership(db, user, workspace_id, "knowledge.write")
    kb = KnowledgeBase(
        workspace_id=workspace_id,
        name=body.name,
        embedding_model=settings.embedding_model,
        embedding_dimensions=settings.embedding_dimensions,
    )
    db.add(kb)
    db.flush()
    return {"id": str(kb.id), "name": kb.name}


@app.get("/api/v1/workspaces/{workspace_id}/knowledge-bases")
def kb_list(workspace_id: uuid.UUID, user: UserDep, db: Session = Depends(get_db)):
    require_membership(db, user, workspace_id, "knowledge.read")
    items = db.scalars(select(KnowledgeBase).where(KnowledgeBase.workspace_id == workspace_id))
    return {"items": [{"id": str(k.id), "name": k.name, "embedding_model": k.embedding_model} for k in items]}


@app.post("/api/v1/workspaces/{workspace_id}/knowledge-bases/{kb_id}/documents")
async def kb_upload(
    workspace_id: uuid.UUID,
    kb_id: uuid.UUID,
    user: UserDep,
    db: Session = Depends(get_db),
    file: UploadFile = File(...),
):
    require_membership(db, user, workspace_id, "knowledge.write")
    kb = db.get(KnowledgeBase, kb_id)
    if kb is None or kb.workspace_id != workspace_id:
        raise NotFound()
    allowed = {
        "application/pdf": ".pdf",
        "text/plain": ".txt",
        "text/markdown": ".md",
    }
    ct = file.content_type or "text/plain"
    if ct not in allowed and not (file.filename or "").endswith((".txt", ".md", ".pdf")):
        raise AppError("unprocessable", "unsupported_file_type", 422)
    data = await file.read()
    if len(data) > settings.max_upload_bytes:
        raise AppError("upload_too_large", "File too large", 413)
    dest_dir = Path(settings.upload_dir) / str(workspace_id)
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / f"{uuid.uuid4()}{allowed.get(ct, '.txt')}"
    dest.write_bytes(data)
    doc = Document(
        workspace_id=workspace_id,
        knowledge_base_id=kb.id,
        filename=file.filename or "upload",
        content_type=ct if ct in allowed else "text/plain",
        size_bytes=len(data),
        storage_path=str(dest),
        status="pending",
        uploaded_by=user.id,
    )
    db.add(doc)
    db.flush()
    ingest_document(db, doc.id)
    return {"id": str(doc.id), "status": doc.status, "failure_reason": doc.failure_reason, "chunk_count": doc.chunk_count}


@app.get("/api/v1/workspaces/{workspace_id}/knowledge-bases/{kb_id}/documents")
def kb_docs(workspace_id: uuid.UUID, kb_id: uuid.UUID, user: UserDep, db: Session = Depends(get_db)):
    require_membership(db, user, workspace_id, "knowledge.read")
    items = db.scalars(
        select(Document).where(Document.workspace_id == workspace_id, Document.knowledge_base_id == kb_id)
    )
    return {
        "items": [
            {
                "id": str(d.id),
                "filename": d.filename,
                "status": d.status,
                "failure_reason": d.failure_reason,
                "chunk_count": d.chunk_count,
            }
            for d in items
        ]
    }


@app.post("/api/v1/workspaces/{workspace_id}/knowledge-bases/{kb_id}/search")
def kb_search(workspace_id: uuid.UUID, kb_id: uuid.UUID, body: SearchIn, user: UserDep, db: Session = Depends(get_db)):
    require_membership(db, user, workspace_id, "execution.write")
    return {"items": hybrid_search(db, str(workspace_id), str(kb_id), body.query, body.k)}


def _require_key_admin(db: Session, user: User) -> None:
    roles = db.scalars(select(Membership.role).where(Membership.user_id == user.id)).all()
    if not any(role in ("admin", "owner") for role in roles):
        raise Forbidden("Only workspace admins can manage provider keys")


@app.get("/api/v1/provider-credentials")
def provider_credentials_get(user: UserDep, db: Session = Depends(get_db)):
    _require_key_admin(db, user)
    return credential_status(db)


@app.put("/api/v1/provider-credentials")
def provider_credentials_put(body: ProviderKeysIn, user: UserDep, db: Session = Depends(get_db)):
    _require_key_admin(db, user)
    result = save_credentials(
        db,
        {
            "openai": body.openai_api_key,
            "anthropic": body.anthropic_api_key,
            "openrouter": body.openrouter_api_key,
        },
        user.id,
    )
    _audit(db, "provider_credentials.updated", user, None, "provider_credentials", None, {"providers": [k for k, v in body.model_dump().items() if v is not None]})
    return result


@app.get("/api/v1/workspaces/{workspace_id}/tools")
def tools_list(workspace_id: uuid.UUID, user: UserDep, db: Session = Depends(get_db)):
    require_membership(db, user, workspace_id, "tool.read")
    apply_stored_credentials(db)
    return {
        "items": [
            {
                "name": s.name,
                "description": s.description,
                "side_effect": s.side_effect,
                "requires_approval": s.requires_approval,
                "input_schema": s.input_model.model_json_schema(),
                "output_schema": s.output_model.model_json_schema(),
                "sandbox": True if "sandbox" in s.name or s.name.endswith("lookup") else False,
            }
            for s in REGISTRY.values()
        ],
        "mcp": list_mcp_resources(),
        "providers": configured_providers(),
    }


@app.post("/api/v1/workspaces/{workspace_id}/evaluation-datasets")
def ds_create(workspace_id: uuid.UUID, body: DatasetIn, user: UserDep, db: Session = Depends(get_db)):
    require_membership(db, user, workspace_id, "evaluation.write")
    ds = EvaluationDataset(
        workspace_id=workspace_id, name=body.name, description=body.description, workflow_id=body.workflow_id
    )
    db.add(ds)
    db.flush()
    return {"id": str(ds.id), "name": ds.name}


@app.get("/api/v1/workspaces/{workspace_id}/evaluation-datasets")
def ds_list(workspace_id: uuid.UUID, user: UserDep, db: Session = Depends(get_db)):
    require_membership(db, user, workspace_id, "evaluation.read")
    items = db.scalars(select(EvaluationDataset).where(EvaluationDataset.workspace_id == workspace_id))
    return {"items": [{"id": str(d.id), "name": d.name, "description": d.description} for d in items]}


@app.get("/api/v1/workspaces/{workspace_id}/evaluation-datasets/{dataset_id}")
def ds_get(workspace_id: uuid.UUID, dataset_id: uuid.UUID, user: UserDep, db: Session = Depends(get_db)):
    require_membership(db, user, workspace_id, "evaluation.read")
    ds = db.get(EvaluationDataset, dataset_id)
    if ds is None or ds.workspace_id != workspace_id:
        raise NotFound()
    cases = db.scalars(select(EvaluationCase).where(EvaluationCase.dataset_id == ds.id))
    return {
        "id": str(ds.id),
        "name": ds.name,
        "cases": [
            {"id": str(c.id), "name": c.name, "category": c.category, "expected": c.expected} for c in cases
        ],
    }


@app.post("/api/v1/workspaces/{workspace_id}/evaluation-datasets/{dataset_id}/cases")
def ds_case(workspace_id: uuid.UUID, dataset_id: uuid.UUID, body: CaseIn, user: UserDep, db: Session = Depends(get_db)):
    require_membership(db, user, workspace_id, "evaluation.write")
    c = EvaluationCase(
        workspace_id=workspace_id,
        dataset_id=dataset_id,
        name=body.name,
        category=body.category,
        input=body.input,
        expected=body.expected,
        assertions=body.assertions,
    )
    db.add(c)
    db.flush()
    return {"id": str(c.id)}


@app.post("/api/v1/workspaces/{workspace_id}/evaluation-runs")
def eval_run(workspace_id: uuid.UUID, body: EvalRunIn, user: UserDep, db: Session = Depends(get_db)):
    require_membership(db, user, workspace_id, "evaluation.write")
    run = EvaluationRun(
        workspace_id=workspace_id,
        dataset_id=body.dataset_id,
        workflow_version_id=body.workflow_version_id,
        created_by=user.id,
        status="queued",
    )
    db.add(run)
    db.flush()
    db.commit()
    from agentops.evaluations.runner import run_evaluation

    run_evaluation(db, run.id)
    db.commit()
    db.refresh(run)
    return JSONResponse({"id": str(run.id), "status": run.status, "summary": run.summary}, status_code=202)


@app.get("/api/v1/workspaces/{workspace_id}/evaluation-runs")
def eval_list(workspace_id: uuid.UUID, user: UserDep, db: Session = Depends(get_db)):
    require_membership(db, user, workspace_id, "evaluation.read")
    items = db.scalars(
        select(EvaluationRun).where(EvaluationRun.workspace_id == workspace_id).order_by(EvaluationRun.created_at.desc())
    )
    return {"items": [{"id": str(r.id), "status": r.status, "summary": r.summary} for r in items]}


@app.get("/api/v1/workspaces/{workspace_id}/evaluation-runs/{run_id}")
def eval_get(workspace_id: uuid.UUID, run_id: uuid.UUID, user: UserDep, db: Session = Depends(get_db)):
    require_membership(db, user, workspace_id, "evaluation.read")
    run = db.get(EvaluationRun, run_id)
    if run is None or run.workspace_id != workspace_id:
        raise NotFound()
    results = db.execute(
        select(EvaluationResult, EvaluationCase)
        .join(EvaluationCase, EvaluationCase.id == EvaluationResult.case_id)
        .where(EvaluationResult.run_id == run.id)
    )
    return {
        "id": str(run.id),
        "status": run.status,
        "summary": run.summary,
        "results": [
            {
                "case": c.name,
                "category": c.category,
                "passed": r.passed,
                "scores": r.scores,
                "execution_id": str(r.execution_id) if r.execution_id else None,
            }
            for r, c in results
        ],
    }


@app.get("/api/v1/workspaces/{workspace_id}/evaluation-runs/compare")
def eval_compare(workspace_id: uuid.UUID, run_a: uuid.UUID, run_b: uuid.UUID, user: UserDep, db: Session = Depends(get_db)):
    require_membership(db, user, workspace_id, "evaluation.read")
    a, b = db.get(EvaluationRun, run_a), db.get(EvaluationRun, run_b)
    return {"run_a": a.summary if a else None, "run_b": b.summary if b else None}


@app.get("/api/v1/workspaces/{workspace_id}/metrics/overview")
def metrics(workspace_id: uuid.UUID, user: UserDep, db: Session = Depends(get_db)):
    require_membership(db, user, workspace_id, "metrics.read")
    total = db.scalar(select(func.count()).select_from(Execution).where(Execution.workspace_id == workspace_id)) or 0
    completed = db.scalar(
        select(func.count()).select_from(Execution).where(
            Execution.workspace_id == workspace_id, Execution.status == "completed"
        )
    ) or 0
    active = db.scalar(
        select(func.count()).select_from(Execution).where(
            Execution.workspace_id == workspace_id, Execution.status.in_(("queued", "running", "awaiting_approval"))
        )
    ) or 0
    pending = db.scalar(
        select(func.count()).select_from(ApprovalRequest).where(
            ApprovalRequest.workspace_id == workspace_id, ApprovalRequest.status == "pending"
        )
    ) or 0
    error_code = Execution.error["code"].as_string()
    failed_rows = db.execute(
        select(error_code, func.count())
        .where(Execution.workspace_id == workspace_id, Execution.status == "failed")
        .group_by(error_code)
    )
    recent = db.scalars(
        select(Execution).where(Execution.workspace_id == workspace_id).order_by(Execution.created_at.desc()).limit(10)
    )
    spend = db.scalar(
        select(func.coalesce(func.sum(Execution.total_cost_estimate), 0)).where(Execution.workspace_id == workspace_id)
    )
    return {
        "success_rate": (completed / total) if total else None,
        "active_executions": active,
        "pending_approvals": pending,
        "estimated_spend": float(spend or 0),
        "total_executions": total,
        "failure_breakdown": [{"code": c or "unknown", "count": n} for c, n in failed_rows],
        "recent": [_ex_out(e) for e in recent],
        "empty": total == 0,
    }


@app.get("/api/v1/workspaces/{workspace_id}/audit-events")
def audit_list(workspace_id: uuid.UUID, user: UserDep, db: Session = Depends(get_db)):
    require_membership(db, user, workspace_id, "audit.read")
    items = db.scalars(
        select(AuditEvent).where(AuditEvent.workspace_id == workspace_id).order_by(AuditEvent.created_at.desc()).limit(100)
    )
    return {
        "items": [
            {
                "id": e.id,
                "action": e.action,
                "resource_type": e.resource_type,
                "resource_id": str(e.resource_id) if e.resource_id else None,
                "created_at": e.created_at.isoformat(),
                "detail": e.detail,
            }
            for e in items
        ]
    }


@app.get("/api/v1/workspaces/{workspace_id}/notifications")
def notif_list(workspace_id: uuid.UUID, user: UserDep, db: Session = Depends(get_db)):
    require_membership(db, user, workspace_id, "workspace.read")
    items = db.scalars(
        select(Notification)
        .where(Notification.workspace_id == workspace_id, Notification.user_id == user.id)
        .order_by(Notification.created_at.desc())
        .limit(50)
    )
    return {
        "items": [
            {"id": str(n.id), "type": n.type, "payload": n.payload, "read_at": n.read_at.isoformat() if n.read_at else None}
            for n in items
        ]
    }


def _wf(db, ws, wf_id) -> Workflow:
    wf = db.get(Workflow, wf_id)
    if wf is None or wf.workspace_id != ws:
        raise NotFound()
    return wf


def _wf_out(db, wf: Workflow) -> dict:
    versions = db.scalars(
        select(WorkflowVersion)
        .where(WorkflowVersion.workflow_id == wf.id)
        .order_by(WorkflowVersion.version_number.desc())
    )
    return {
        "id": str(wf.id),
        "name": wf.name,
        "description": wf.description,
        "draft_graph": wf.draft_graph,
        "lock_version": wf.lock_version,
        "versions": [{"id": str(v.id), "version_number": v.version_number, "status": v.status} for v in versions],
    }


def _ex(db, ws, eid) -> Execution:
    ex = db.get(Execution, eid)
    if ex is None or ex.workspace_id != ws:
        raise NotFound()
    return ex


def _ex_out(e: Execution) -> dict:
    return {
        "id": str(e.id),
        "workflow_version_id": str(e.workflow_version_id),
        "status": e.status,
        "current_node_id": e.current_node_id,
        "output": e.output,
        "error": e.error,
        "total_input_tokens": e.total_input_tokens,
        "total_output_tokens": e.total_output_tokens,
        "total_cost_estimate": float(e.total_cost_estimate or 0),
        "created_at": e.created_at.isoformat() if e.created_at else None,
        "started_at": e.started_at.isoformat() if e.started_at else None,
        "completed_at": e.completed_at.isoformat() if e.completed_at else None,
    }


def _step_out(s: ExecutionStep) -> dict:
    return {
        "id": str(s.id),
        "node_id": s.node_id,
        "node_type": s.node_type,
        "status": s.status,
        "input": s.input,
        "output": s.output,
        "error": s.error,
        "duration_ms": s.duration_ms,
        "input_tokens": s.input_tokens,
        "output_tokens": s.output_tokens,
    }


def _ev_out(e: ExecutionEvent) -> dict:
    return {
        "id": e.id,
        "sequence": e.sequence,
        "event_type": e.event_type,
        "payload": e.payload,
        "created_at": e.created_at.isoformat() if e.created_at else None,
    }


def _appr_out(a: ApprovalRequest) -> dict:
    return {
        "id": str(a.id),
        "execution_id": str(a.execution_id),
        "tool_name": a.tool_name,
        "action_payload": a.action_payload,
        "payload_hash": a.payload_hash,
        "risk_level": a.risk_level,
        "evidence": a.evidence,
        "expected_side_effects": a.expected_side_effects,
        "status": a.status,
        "decision_reason": a.decision_reason,
        "requested_at": a.requested_at.isoformat() if a.requested_at else None,
        "expires_at": a.expires_at.isoformat() if a.expires_at else None,
        "sandbox": True,
    }


def create_app() -> FastAPI:
    return app
