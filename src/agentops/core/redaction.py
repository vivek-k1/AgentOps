import re
from typing import Any

_KEY = re.compile(r"(api)?[_-]?key|token|secret|password|authorization|cookie", re.I)
_VALUE = re.compile(r"(sk-ant-[A-Za-z0-9_-]{8,}|sk-[A-Za-z0-9]{16,}|AIza[0-9A-Za-z_-]{20,})")
_PAN = re.compile(r"\b(\d{4}[-\s]?){3}\d{4}\b")


def redact(value: Any) -> Any:
    if isinstance(value, dict):
        out = {}
        for k, v in value.items():
            if _KEY.search(str(k)):
                out[k] = "[redacted]"
            else:
                out[k] = redact(v)
        return out
    if isinstance(value, list):
        return [redact(v) for v in value]
    if isinstance(value, str):
        value = _VALUE.sub("[redacted]", value)
        value = _PAN.sub(lambda m: "****" + m.group(0)[-4:], value)
        return value
    return value
