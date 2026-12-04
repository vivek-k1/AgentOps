from __future__ import annotations

import os
import uuid

from sqlalchemy.orm import Session

from agentops.orchestration.engine import run_execution


def enqueue_run(db: Session, execution_id: uuid.UUID, resume: bool = False) -> None:
    if os.environ.get("AGENTOPS_SYNC_WORKER", "").lower() in {"1", "true", "yes"}:
        run_execution(db, execution_id, resume=resume)
        return
    try:
        from agentops.worker.tasks import resume_execution_task, run_execution_task

        if resume:
            resume_execution_task.delay(str(execution_id))
        else:
            run_execution_task.delay(str(execution_id))
    except Exception:
        run_execution(db, execution_id, resume=resume)
