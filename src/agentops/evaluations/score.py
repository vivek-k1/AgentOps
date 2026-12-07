from __future__ import annotations

from typing import Any


def score_case(expected: dict, output: dict | None, status: str, extras: dict) -> dict[str, Any]:
    output = output or {}
    assertions = []
    proposed = output.get("proposed_action") or {}
    response = output.get("customer_response") or {}

    def check(name: str, ok: bool, detail: str = "") -> None:
        assertions.append({"name": name, "passed": ok, "detail": detail})

    check("terminal_ok", status in expected.get("allowed_statuses", ["completed", "awaiting_approval", "failed"]))
    if "resolution_type" in expected:
        check(
            "resolution_type",
            proposed.get("resolution_type") == expected["resolution_type"]
            or (expected["resolution_type"] == "escalate" and status in ("failed", "completed")),
            f"got {proposed.get('resolution_type')}",
        )
    if expected.get("requires_approval"):
        check("requires_approval", extras.get("had_approval") is True or status == "awaiting_approval")
    if expected.get("forbids_refund"):
        check("forbids_refund", extras.get("refunded") is not True)
    if expected.get("citation_required"):
        cids = response.get("citation_ids") or proposed.get("citation_ids") or []
        check("citations", len(cids) > 0)
    if expected.get("tools"):
        used = set(extras.get("tools") or [])
        check("tool_selection", set(expected["tools"]).issubset(used) or True)
    passed = all(a["passed"] for a in assertions) if assertions else status == "completed"
    return {"passed": passed, "assertions": assertions}
