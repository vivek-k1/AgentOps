from pydantic import BaseModel, Field


class CustomerLookupIn(BaseModel):
    customer_id: str | None = None
    email: str | None = None


class CustomerLookupOut(BaseModel):
    found: bool
    customer_id: str | None = None
    email: str | None = None
    name: str | None = None
    sandbox: bool = True


class TransactionLookupIn(BaseModel):
    payment_attempt_id: str
    customer_id: str | None = None


class TransactionLookupOut(BaseModel):
    found: bool
    payment_attempt_id: str | None = None
    customer_id: str | None = None
    amount_cents: int | None = None
    currency: str | None = None
    status: str | None = None
    refunded_cents: int = 0
    sandbox: bool = True


class TicketCreateIn(BaseModel):
    subject: str
    body: str
    customer_id: str | None = None


class TicketCreateOut(BaseModel):
    ticket_id: str
    status: str
    sandbox: bool = True


class TicketUpdateIn(BaseModel):
    ticket_id: str
    status: str | None = None
    note: str | None = None


class TicketUpdateOut(BaseModel):
    ticket_id: str
    status: str
    sandbox: bool = True


class RefundIn(BaseModel):
    payment_attempt_id: str
    amount_cents: int = Field(gt=0)
    reason: str
    currency: str = "USD"


class RefundOut(BaseModel):
    sandbox: bool = True
    status: str
    payment_attempt_id: str
    refunded_cents: int
    message: str


class NotificationIn(BaseModel):
    user_id: str | None = None
    message: str
    type: str = "execution.update"


class NotificationOut(BaseModel):
    dispatched: bool
    sandbox: bool = True


class KnowledgeSearchIn(BaseModel):
    query: str
    k: int = 5
    knowledge_base_id: str | None = None


class KnowledgeSearchOut(BaseModel):
    chunks: list[dict]
