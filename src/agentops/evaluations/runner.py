from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from agentops.core.config import settings
from agentops.db.models import (
    EvaluationCase,
    EvaluationResult,
    EvaluationRun,
    Execution,
    ToolInvocation,
)
from agentops.evaluations.score import score_case
from agentops.orchestration.engine import run_execution


def run_evaluation(db: Session, run_id: uuid.UUID) -> None:
    run = db.get(EvaluationRun, run_id)
    if run is None:
        return
    run.status = "running"
    run.started_at = datetime.now(UTC)
    db.flush()
    cases = list(db.scalars(select(EvaluationCase).where(EvaluationCase.dataset_id == run.dataset_id)))
    passed = 0
    for case in cases:
        deadline = datetime.now(UTC) + timedelta(seconds=settings.execution_deadline_seconds)
        ex = Execution(
            workspace_id=run.workspace_id,
            workflow_version_id=run.workflow_version_id,
            status="queued",
            trigger_input=case.input,
            deadline_at=deadline,
            created_by=run.created_by,
            idempotency_key=f"eval:{run.id}:{case.id}",
        )
        db.add(ex)
        db.flush()
        run_execution(db, ex.id)
        db.refresh(ex)
        tools = [
            t.tool_name
            for t in db.scalars(select(ToolInvocation).where(ToolInvocation.execution_id == ex.id))
        ]
        extras = {
            "had_approval": ex.status == "awaiting_approval",
            "refunded": "sandbox_refund_execute" in tools,
            "tools": tools,
        }
        scores = score_case(case.expected, ex.output, ex.status, extras)
        if scores["passed"]:
            passed += 1
        latency = None
        if ex.started_at and ex.completed_at:
            latency = int((ex.completed_at - ex.started_at).total_seconds() * 1000)
        db.add(
            EvaluationResult(
                workspace_id=run.workspace_id,
                run_id=run.id,
                case_id=case.id,
                execution_id=ex.id,
                passed=scores["passed"],
                scores=scores,
                latency_ms=latency,
                input_tokens=ex.total_input_tokens,
                output_tokens=ex.total_output_tokens,
                cost_estimate=float(ex.total_cost_estimate or 0),
                error=ex.error,
            )
        )
    run.status = "completed"
    run.completed_at = datetime.now(UTC)
    run.summary = {
        "total": len(cases),
        "passed": passed,
        "pass_rate": (passed / len(cases)) if cases else 0,
    }
    db.flush()
