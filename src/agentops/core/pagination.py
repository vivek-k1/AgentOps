import base64
import json
from typing import Any


def encode_cursor(created_at: str, id_: str) -> str:
    return base64.urlsafe_b64encode(json.dumps({"t": created_at, "id": id_}).encode()).decode()


def decode_cursor(cursor: str) -> dict[str, Any]:
    raw = json.loads(base64.urlsafe_b64decode(cursor.encode()))
    return raw
