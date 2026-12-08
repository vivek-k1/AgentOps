"""Measure flagship workflow latency with TestProvider. Does not invent live-LLM numbers."""

from __future__ import annotations

import statistics
import time


def main() -> None:
    print("AgentOps benchmark (TestProvider, local process)")
    print("This script requires a migrated database and seed data.")
    print("Conditions: N sequential runs of the flagship graph via run_execution.")
    try:
        from sqlalchemy import select

        from agentops.db.models import WorkflowVersion, Workspace
        from agentops.db.session import SessionLocal
    except Exception as e:
        print(f"not yet runnable: {e}")
        return
    db = SessionLocal()
    try:
        ws = db.scalar(select(Workspace).where(Workspace.is_demo.is_(True)))
        if ws is None:
            print("not yet measured: demo workspace missing (run scripts/seed_demo.py)")
            return
        ver = db.scalar(select(WorkflowVersion).where(WorkflowVersion.workspace_id == ws.id))
        if ver is None:
            print("not yet measured: no published version")
            return
        from datetime import UTC, datetime, timedelta

        from agentops.db.models import Execution, User
        from agentops.orchestration.engine import run_execution

        user = db.get(User, ws.created_by)
        times = []
        n = 5
        for i in range(n):
            ex = Execution(
                workspace_id=ws.id,
                workflow_version_id=ver.id,
                status="queued",
                trigger_input={
                    "customer_id": "cust_demo_001",
                    "payment_attempt_id": "pay_demo_failed_001",
                    "message": "My card was declined on a failed payment, please refund.",
                },
                deadline_at=datetime.now(UTC) + timedelta(minutes=5),
                created_by=user.id,
                idempotency_key=f"bench-{time.time()}-{i}",
            )
            db.add(ex)
            db.commit()
            t0 = time.perf_counter()
            run_execution(db, ex.id)
            db.commit()
            times.append((time.perf_counter() - t0) * 1000)
            db.refresh(ex)
            print(f"  run {i} status={ex.status} {times[-1]:.1f}ms")
        print(f"N={n} p50={statistics.median(times):.1f}ms p95={sorted(times)[int(0.95 * (n - 1))]:.1f}ms")
        print("Tokens/cost: n/a for TestProvider")
    finally:
        db.close()


if __name__ == "__main__":
    main()
