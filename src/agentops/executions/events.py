from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from agentops.core.redaction import redact
from agentops.db.models import ExecutionEvent

try:
    import redis

    from agentops.core.config import settings

    _r = redis.from_url(settings.redis_url)
except Exception:
    _r = None


def emit(db: Session, execution_id: uuid.UUID, workspace_id: uuid.UUID, event_type: str, payload: dict) -> ExecutionEvent:
    seq = db.scalar(
        select(func.coalesce(func.max(ExecutionEvent.sequence), 0)).where(
            ExecutionEvent.execution_id == execution_id
        )
    )
    event = ExecutionEvent(
        execution_id=execution_id,
        workspace_id=workspace_id,
        sequence=int(seq) + 1,
        event_type=event_type,
        payload=redact(payload),
    )
    db.add(event)
    db.flush()
    if _r is not None:
        try:
            _r.publish(
                f"exec:{execution_id}",
                json.dumps(
                    {
                        "id": event.id,
                        "sequence": event.sequence,
                        "event_type": event_type,
                        "payload": event.payload,
                        "created_at": datetime.now(UTC).isoformat(),
                    }
                ),
            )
        except Exception:
            pass
    return event
