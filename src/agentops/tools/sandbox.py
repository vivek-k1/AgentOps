import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from agentops.db.models import Notification, SandboxCustomer, SandboxTicket, SandboxTransaction
from agentops.tools.registry import ToolContext


def lookup_customer(args: dict, ctx: ToolContext) -> dict:
    db: Session = ctx.db
    q = select(SandboxCustomer).where(SandboxCustomer.workspace_id == uuid.UUID(ctx.workspace_id))
    if args.get("customer_id"):
        q = q.where(SandboxCustomer.external_id == args["customer_id"])
    elif args.get("email"):
        q = q.where(SandboxCustomer.email == args["email"].lower())
    else:
        return {"found": False, "sandbox": True}
    row = db.scalar(q)
    if not row:
        return {"found": False, "sandbox": True}
    return {
        "found": True,
        "customer_id": row.external_id,
        "email": row.email,
        "name": row.name,
        "sandbox": True,
    }


def lookup_transaction(args: dict, ctx: ToolContext) -> dict:
    db: Session = ctx.db
    row = db.scalar(
        select(SandboxTransaction).where(
            SandboxTransaction.workspace_id == uuid.UUID(ctx.workspace_id),
            SandboxTransaction.external_id == args["payment_attempt_id"],
        )
    )
    if not row:
        return {"found": False, "sandbox": True, "payment_attempt_id": args["payment_attempt_id"]}
    return {
        "found": True,
        "payment_attempt_id": row.external_id,
        "customer_id": row.customer_external_id,
        "amount_cents": row.amount_cents,
        "currency": row.currency,
        "status": row.status,
        "refunded_cents": row.refunded_cents,
        "sandbox": True,
    }


def create_ticket(args: dict, ctx: ToolContext) -> dict:
    db: Session = ctx.db
    t = SandboxTicket(
        workspace_id=uuid.UUID(ctx.workspace_id),
        subject=args["subject"],
        body=args["body"],
        customer_external_id=args.get("customer_id"),
    )
    db.add(t)
    db.flush()
    return {"ticket_id": str(t.id), "status": t.status, "sandbox": True}


def update_ticket(args: dict, ctx: ToolContext) -> dict:
    db: Session = ctx.db
    t = db.get(SandboxTicket, uuid.UUID(args["ticket_id"]))
    if t is None or str(t.workspace_id) != ctx.workspace_id:
        return {"ticket_id": args["ticket_id"], "status": "not_found", "sandbox": True}
    if args.get("status"):
        t.status = args["status"]
    db.flush()
    return {"ticket_id": str(t.id), "status": t.status, "sandbox": True}


def sandbox_refund(args: dict, ctx: ToolContext) -> dict:
    db: Session = ctx.db
    row = db.scalar(
        select(SandboxTransaction).where(
            SandboxTransaction.workspace_id == uuid.UUID(ctx.workspace_id),
            SandboxTransaction.external_id == args["payment_attempt_id"],
        )
    )
    if row is None:
        return {
            "sandbox": True,
            "status": "not_found",
            "payment_attempt_id": args["payment_attempt_id"],
            "refunded_cents": 0,
            "message": "SANDBOX: transaction not found",
        }
    amount = args["amount_cents"]
    remaining = row.amount_cents - row.refunded_cents
    applied = min(amount, remaining)
    row.refunded_cents += applied
    if row.refunded_cents >= row.amount_cents:
        row.status = "refunded_sandbox"
    db.flush()
    return {
        "sandbox": True,
        "status": "refunded" if applied else "noop",
        "payment_attempt_id": row.external_id,
        "refunded_cents": applied,
        "message": "SANDBOX refund executed. No real money moved.",
    }


def dispatch_notification(args: dict, ctx: ToolContext) -> dict:
    db: Session = ctx.db
    uid = args.get("user_id") or ctx.user_id
    db.add(
        Notification(
            workspace_id=uuid.UUID(ctx.workspace_id),
            user_id=uuid.UUID(uid),
            type=args.get("type", "execution.update"),
            payload={"message": args["message"], "sandbox": True},
        )
    )
    db.flush()
    return {"dispatched": True, "sandbox": True}
