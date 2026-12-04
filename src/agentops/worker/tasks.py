from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import select

from agentops.db.models import ApprovalRequest, Execution
from agentops.db.session import SessionLocal
from agentops.knowledge.ingest import ingest_document
from agentops.orchestration.engine import run_execution
from agentops.tools.builtin import load_builtin_tools
from agentops.worker.app import celery_app

load_builtin_tools()


@celery_app.task(name="agentops.worker.tasks.run_execution", acks_late=True)
def run_execution_task(execution_id: str) -> None:
    db = SessionLocal()
    try:
        run_execution(db, uuid.UUID(execution_id), resume=False)
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


@celery_app.task(name="agentops.worker.tasks.resume_execution", acks_late=True)
def resume_execution_task(execution_id: str) -> None:
    db = SessionLocal()
    try:
        run_execution(db, uuid.UUID(execution_id), resume=True)
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


@celery_app.task(name="agentops.worker.tasks.ingest_document")
def ingest_document_task(document_id: str) -> None:
    db = SessionLocal()
    try:
        ingest_document(db, uuid.UUID(document_id))
        db.commit()
    finally:
        db.close()


@celery_app.task(name="agentops.worker.tasks.run_evaluation")
def run_evaluation_task(run_id: str) -> None:
    from agentops.evaluations.runner import run_evaluation

    db = SessionLocal()
    try:
        run_evaluation(db, uuid.UUID(run_id))
        db.commit()
    finally:
        db.close()


@celery_app.task(name="agentops.worker.tasks.housekeeping")
def housekeeping() -> None:
    db = SessionLocal()
    try:
        now = datetime.now(UTC)
        pending = db.scalars(
            select(ApprovalRequest).where(
                ApprovalRequest.status == "pending", ApprovalRequest.expires_at < now
            )
        )
        for req in pending:
            req.status = "expired"
            ex = db.get(Execution, req.execution_id)
            if ex and ex.status == "awaiting_approval":
                ex.status = "timed_out"
                ex.completed_at = now
                ex.error = {"code": "timed_out", "message": "Approval expired"}
        late = db.scalars(
            select(Execution).where(Execution.status.in_(("queued", "running")), Execution.deadline_at < now)
        )
        for ex in late:
            ex.status = "timed_out"
            ex.completed_at = now
            ex.error = {"code": "timed_out", "message": "Execution deadline exceeded"}
        db.commit()
    finally:
        db.close()
