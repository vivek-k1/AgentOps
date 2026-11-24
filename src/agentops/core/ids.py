import hashlib
import json
import uuid
from typing import Any


def new_id() -> uuid.UUID:
    return uuid.uuid4()


def sha256_hex(data: str | bytes) -> str:
    if isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), default=str)


def payload_hash(tool_name: str, arguments: dict, workflow_version_id: str) -> str:
    blob = canonical_json({"tool_name": tool_name, "arguments": arguments}) + str(workflow_version_id)
    return sha256_hex(blob)
