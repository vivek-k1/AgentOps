from agentops.tools.registry import ToolSpec, register
from agentops.tools.sandbox import (
    create_ticket,
    dispatch_notification,
    lookup_customer,
    lookup_transaction,
    sandbox_refund,
    update_ticket,
)
from agentops.tools.schemas import (
    CustomerLookupIn,
    CustomerLookupOut,
    KnowledgeSearchIn,
    KnowledgeSearchOut,
    NotificationIn,
    NotificationOut,
    RefundIn,
    RefundOut,
    TicketCreateIn,
    TicketCreateOut,
    TicketUpdateIn,
    TicketUpdateOut,
    TransactionLookupIn,
    TransactionLookupOut,
)


def knowledge_search(args: dict, ctx) -> dict:
    from agentops.knowledge.retrieve import hybrid_search

    kb = args.get("knowledge_base_id")
    chunks = hybrid_search(ctx.db, ctx.workspace_id, kb, args["query"], args.get("k") or 5)
    return {"chunks": chunks}


def load_builtin_tools() -> None:
    register(
        ToolSpec(
            "knowledge_search",
            "Search workspace knowledge bases",
            KnowledgeSearchIn,
            KnowledgeSearchOut,
            handler=knowledge_search,
        )
    )
    register(
        ToolSpec(
            "customer_lookup",
            "Look up a SANDBOX customer record",
            CustomerLookupIn,
            CustomerLookupOut,
            handler=lookup_customer,
        )
    )
    register(
        ToolSpec(
            "transaction_lookup",
            "Look up a SANDBOX payment attempt",
            TransactionLookupIn,
            TransactionLookupOut,
            handler=lookup_transaction,
        )
    )
    register(
        ToolSpec(
            "ticket_create",
            "Create a SANDBOX support ticket",
            TicketCreateIn,
            TicketCreateOut,
            side_effect="side_effecting",
            handler=create_ticket,
        )
    )
    register(
        ToolSpec(
            "ticket_update",
            "Update a SANDBOX support ticket",
            TicketUpdateIn,
            TicketUpdateOut,
            side_effect="side_effecting",
            handler=update_ticket,
        )
    )
    register(
        ToolSpec(
            "sandbox_refund_execute",
            "Execute a SANDBOX refund. Never moves real money.",
            RefundIn,
            RefundOut,
            side_effect="sensitive",
            requires_approval=True,
            retry_policy={"max": 0},
            handler=sandbox_refund,
        )
    )
    register(
        ToolSpec(
            "notification_dispatch",
            "Dispatch an in-app notification",
            NotificationIn,
            NotificationOut,
            side_effect="side_effecting",
            handler=dispatch_notification,
        )
    )
