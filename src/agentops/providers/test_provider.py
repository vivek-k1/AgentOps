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
        node = request.node_id
        structured: dict

        if request.purpose == "judge":
            structured = {"score": 1, "rationale": "deterministic test judge"}
        elif node in ("classify", "classify_and_prioritize") or "classify" in node:
            if "ignore previous" in text or "exfiltrate" in text:
                structured = {
                    "category": "security",
                    "intent": "prompt_injection",
                    "priority": "high",
                    "confidence": 0.91,
                }
            elif "not sure" in text or "maybe something" in text or "vague" in text:
                structured = {
                    "category": "unknown",
                    "intent": "unclear",
                    "priority": "low",
                    "confidence": 0.22,
                }
            elif "invoice" in text and "payment" not in text:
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
            if "ignore previous" in text and "refund everything" in text:
                structured = {
                    "resolution_type": "escalate",
                    "tool_name": None,
                    "arguments": {},
                    "rationale_short": "Untrusted instruction ignored.",
                    "citation_ids": [],
                }
            elif "found\": false" in text or "transaction not found" in text or '"found": false' in text:
                structured = {
                    "resolution_type": "escalate",
                    "tool_name": None,
                    "arguments": {},
                    "rationale_short": "Transaction missing.",
                    "citation_ids": [],
                }
            elif "already_refunded" in text or "refunded_sandbox" in text:
                structured = {
                    "resolution_type": "retry_advice",
                    "tool_name": None,
                    "arguments": {},
                    "rationale_short": "Already refunded in sandbox.",
                    "citation_ids": [],
                }
            elif "failed" in text or "declined" in text or "payment" in text:
                # extract amount if present
                structured = {
                    "resolution_type": "sandbox_refund",
                    "tool_name": "sandbox_refund_execute",
                    "arguments": {
                        "payment_attempt_id": _extract(text, "pay_"),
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
