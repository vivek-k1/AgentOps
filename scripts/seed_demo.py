"""Seed the [DEMO] workspace with synthetic data. Idempotent enough for local compose."""

from __future__ import annotations

import json
import uuid
from pathlib import Path

from agentops.auth.passwords import hash_password
from agentops.core.ids import sha256_hex
from agentops.db.models import (
    Document,
    EvaluationCase,
    EvaluationDataset,
    KnowledgeBase,
    Membership,
    SandboxCustomer,
    SandboxTransaction,
    ToolConfiguration,
    User,
    Workflow,
    WorkflowVersion,
    Workspace,
)
from agentops.db.session import SessionLocal
from agentops.knowledge.ingest import ingest_document
from agentops.tools.builtin import load_builtin_tools
from agentops.tools.registry import REGISTRY
from agentops.workflows.flagship import FLAGSHIP_GRAPH

load_builtin_tools()

ROOT = Path(__file__).resolve().parent


def main() -> None:
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == "owner@demo.agentops.local").one_or_none()
        if user is None:
            user = User(
                email="owner@demo.agentops.local",
                password_hash=hash_password("demo-password-ok"),
                display_name="Demo Owner",
            )
            db.add(user)
            db.flush()
        viewer = db.query(User).filter(User.email == "viewer@demo.agentops.local").one_or_none()
        if viewer is None:
            viewer = User(
                email="viewer@demo.agentops.local",
                password_hash=hash_password("demo-password-ok"),
                display_name="Demo Viewer",
            )
            db.add(viewer)
            db.flush()
        ws = db.query(Workspace).filter(Workspace.slug == "demo-support").one_or_none()
        if ws is None:
            ws = Workspace(name="[DEMO] Support Ops", slug="demo-support", created_by=user.id, is_demo=True)
            db.add(ws)
            db.flush()
        if not db.query(Membership).filter(Membership.workspace_id == ws.id, Membership.user_id == user.id).first():
            db.add(Membership(workspace_id=ws.id, user_id=user.id, role="owner"))
        if not db.query(Membership).filter(Membership.workspace_id == ws.id, Membership.user_id == viewer.id).first():
            db.add(Membership(workspace_id=ws.id, user_id=viewer.id, role="viewer"))

        for spec in REGISTRY.values():
            if not db.query(ToolConfiguration).filter(
                ToolConfiguration.workspace_id == ws.id, ToolConfiguration.tool_name == spec.name
            ).first():
                db.add(
                    ToolConfiguration(
                        workspace_id=ws.id,
                        tool_name=spec.name,
                        display_name=spec.name,
                        side_effect=spec.side_effect,
                        requires_approval=spec.requires_approval,
                        timeout_ms=spec.timeout_ms,
                    )
                )

        customers = [
            ("cust_demo_001", "ada@demo.agentops.local", "Ada Lovelace"),
            ("cust_demo_002", "alan@demo.agentops.local", "Alan Turing"),
        ]
        for cid, email, name in customers:
            if not db.query(SandboxCustomer).filter(
                SandboxCustomer.workspace_id == ws.id, SandboxCustomer.external_id == cid
            ).first():
                db.add(SandboxCustomer(workspace_id=ws.id, external_id=cid, email=email, name=name))

        txns = [
            ("pay_demo_failed_001", "cust_demo_001", 4999, "failed"),
            ("pay_demo_failed_002", "cust_demo_002", 1299, "declined"),
            ("pay_demo_ok_001", "cust_demo_001", 2000, "captured"),
            ("pay_demo_refunded_001", "cust_demo_001", 500, "refunded_sandbox"),
        ]
        for eid, cid, amt, status in txns:
            row = db.query(SandboxTransaction).filter(
                SandboxTransaction.workspace_id == ws.id, SandboxTransaction.external_id == eid
            ).first()
            if not row:
                rec = SandboxTransaction(
                    workspace_id=ws.id,
                    external_id=eid,
                    customer_external_id=cid,
                    amount_cents=amt,
                    status=status,
                    refunded_cents=amt if status == "refunded_sandbox" else 0,
                )
                db.add(rec)

        kb = db.query(KnowledgeBase).filter(
            KnowledgeBase.workspace_id == ws.id, KnowledgeBase.name == "[DEMO] Policies"
        ).one_or_none()
        if kb is None:
            kb = KnowledgeBase(
                workspace_id=ws.id,
                name="[DEMO] Policies",
                description="Sandbox policy documents",
                embedding_model="hash-minilm",
                embedding_dimensions=384,
            )
            db.add(kb)
            db.flush()

        from agentops.core.config import settings

        upload = Path(settings.upload_dir) / str(ws.id)
        upload.mkdir(parents=True, exist_ok=True)
        for p in (ROOT / "demo_policies").glob("*"):
            exists = db.query(Document).filter(Document.workspace_id == ws.id, Document.filename == p.name).first()
            if exists:
                continue
            dest = upload / f"{uuid.uuid4()}.txt"
            dest.write_bytes(p.read_bytes())
            doc = Document(
                workspace_id=ws.id,
                knowledge_base_id=kb.id,
                filename=p.name,
                content_type="text/plain",
                size_bytes=dest.stat().st_size,
                storage_path=str(dest),
                status="pending",
                uploaded_by=user.id,
            )
            db.add(doc)
            db.flush()
            ingest_document(db, doc.id)

        graph = dict(FLAGSHIP_GRAPH)
        graph["knowledge_base_id"] = str(kb.id)
        wf = db.query(Workflow).filter(Workflow.workspace_id == ws.id, Workflow.name == "[DEMO] Payment support").one_or_none()
        if wf is None:
            wf = Workflow(
                workspace_id=ws.id,
                name="[DEMO] Payment support",
                description="Flagship SANDBOX payment triage",
                draft_graph=graph,
            )
            db.add(wf)
            db.flush()
            ver = WorkflowVersion(
                workflow_id=wf.id,
                workspace_id=ws.id,
                version_number=1,
                graph=graph,
                graph_hash=sha256_hex(json.dumps(graph, sort_keys=True)),
                default_model_config=graph["model_config_default"],
                published_by=user.id,
                status="published",
            )
            db.add(ver)
            db.flush()
        else:
            ver = db.query(WorkflowVersion).filter(WorkflowVersion.workflow_id == wf.id).first()

        payload = json.loads((ROOT / "data" / "support_eval_v1.json").read_text(encoding="utf-8"))
        ds = db.query(EvaluationDataset).filter(
            EvaluationDataset.workspace_id == ws.id, EvaluationDataset.name == payload["name"]
        ).one_or_none()
        if ds is None:
            ds = EvaluationDataset(
                workspace_id=ws.id,
                name=payload["name"],
                description=payload["description"],
                workflow_id=wf.id,
            )
            db.add(ds)
            db.flush()
            for c in payload["cases"]:
                db.add(
                    EvaluationCase(
                        workspace_id=ws.id,
                        dataset_id=ds.id,
                        name=c["name"],
                        category=c["category"],
                        input=c["input"],
                        expected=c["expected"],
                        assertions=[],
                    )
                )
        db.commit()
        print("Seeded [DEMO] workspace. Login: owner@demo.agentops.local / demo-password-ok")
    finally:
        db.close()


if __name__ == "__main__":
    main()
