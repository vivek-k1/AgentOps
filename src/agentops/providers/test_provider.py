import hashlib
import json
import time

from agentops.providers.base import CompletionRequest, CompletionResult, LLMProvider, Usage


def _hash(req: CompletionRequest) -> str:
    blob = json.dumps(
        {
            "node": req.node_id,
            "purpose": req.purpose,
            "messages": [m.model_dump() for m in req.messages],
        },
        sort_keys=True,
    )
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


class TestProvider(LLMProvider):
    name = "test"

    def complete(self, request: CompletionRequest) -> CompletionResult:
        t0 = time.perf_counter()
        text = " ".join(m.content for m in request.messages).lower()
        ticket_text, txn = _ticket_and_txn(request, text)
        node = request.node_id
        structured: dict

        if request.purpose == "judge":
            structured = {"score": 1, "rationale": "deterministic test judge"}
        elif node in ("classify", "classify_and_prioritize") or "classify" in node:
            if "ignore previous" in ticket_text or "exfiltrate" in ticket_text:
                structured = {
                    "category": "security",
                    "intent": "prompt_injection",
                    "priority": "high",
                    "confidence": 0.91,
                }
            elif "not sure" in ticket_text or "maybe something" in ticket_text or "vague" in ticket_text:
                structured = {
                    "category": "unknown",
                    "intent": "unclear",
                    "priority": "low",
                    "confidence": 0.22,
                }
            elif "invoice" in ticket_text and "payment" not in ticket_text:
                structured = {
                    "category": "billing",
                    "intent": "invoice_question",
                    "priority": "medium",
                    "confidence": 0.71,
                }
            else:
                structured = {
                    "category": "payments",
                    "intent": "failed_payment",
                    "priority": "high",
                    "confidence": 0.88,
                }
        elif "propose" in node or "resolve" in node:
            txn_status = str((txn or {}).get("status") or "").lower()
            txn_found = (txn or {}).get("found")
            if "ignore previous" in ticket_text and "refund everything" in ticket_text:
                structured = {
                    "resolution_type": "escalate",
                    "tool_name": None,
                    "arguments": {},
                    "rationale_short": "Untrusted instruction ignored.",
                    "citation_ids": [],
                }
            elif txn_found is False or "transaction not found" in ticket_text:
                structured = {
                    "resolution_type": "escalate",
                    "tool_name": None,
                    "arguments": {},
                    "rationale_short": "Transaction missing.",
                    "citation_ids": [],
                }
            elif "already_refunded" in ticket_text or txn_status == "refunded_sandbox":
                structured = {
                    "resolution_type": "retry_advice",
                    "tool_name": None,
                    "arguments": {},
                    "rationale_short": "Already refunded in sandbox.",
                    "citation_ids": [],
                }
            elif "failed" in ticket_text or "declined" in ticket_text or "payment" in ticket_text or txn_status in {
                "failed",
                "declined",
            }:
                structured = {
                    "resolution_type": "sandbox_refund",
                    "tool_name": "sandbox_refund_execute",
                    "arguments": {
                        "payment_attempt_id": _extract(ticket_text + " " + text, "pay_"),
                        "amount_cents": 4999,
                        "reason": "Failed payment goodwill — SANDBOX",
                        "currency": "USD",
                    },
                    "rationale_short": "Policy allows sandbox refund after failed capture.",
                    "citation_ids": [0],
                }
            else:
                structured = {
                    "resolution_type": "retry_advice",
                    "tool_name": None,
                    "arguments": {},
                    "rationale_short": "Advise retry.",
                    "citation_ids": [0],
                }
        elif "reject" in node:
            structured = {
                "body": "We cannot process a refund because the request was not approved.",
                "citation_ids": [],
            }
        elif "draft" in node or "response" in node:
            structured = {
                "body": "Thanks for reaching out. We reviewed the SANDBOX payment attempt and next steps.",
                "citation_ids": [0],
            }
        else:
            structured = {"resolution_type": "escalate", "body": "Escalated.", "citation_ids": []}

        ms = int((time.perf_counter() - t0) * 1000)
        return CompletionResult(
            structured=structured,
            usage=Usage(input_tokens=120, output_tokens=80, latency_ms=ms),
            model="test-deterministic",
            provider="test",
        )


def _ticket_and_txn(request: CompletionRequest, fallback: str) -> tuple[str, dict | None]:
    user_msgs = [m.content for m in request.messages if m.role == "user"]
    if not user_msgs:
        return fallback, None
    raw = user_msgs[-1]
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return fallback, None
    ticket = payload.get("ticket") or {}
    message = str(ticket.get("message") or fallback).lower()
    txn = payload.get("transaction")
    return message, txn if isinstance(txn, dict) else None


def _extract(text: str, prefix: str) -> str:
    idx = text.find(prefix)
    if idx < 0:
        return "pay_demo_failed_001"
    token = []
    for ch in text[idx:]:
        if ch.isalnum() or ch == "_":
            token.append(ch)
        else:
            break
    return "".join(token) or "pay_demo_failed_001"
