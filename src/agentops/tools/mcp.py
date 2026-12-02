"""Allowlisted MCP client. Default: in-repo stdio mock reading demo policy files."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from agentops.core.config import settings
from agentops.core.errors import AppError


def mcp_configured() -> bool:
    return bool(settings.mcp_stdio_command)


def list_mcp_resources() -> list[dict]:
    cmd = settings.mcp_stdio_command or ""
    if not cmd:
        # Built-in allowlisted reader for demo policies
        root = Path(__file__).resolve().parents[3] / "scripts" / "demo_policies"
        if not root.exists():
            return []
        return [{"uri": f"file://{p.name}", "name": p.name} for p in root.glob("*")]
    allowed = {h.strip() for h in settings.mcp_allowed_hosts.split(",") if h.strip()}
    binary = cmd.split()[0]
    if ".." in binary or (allowed and "localhost" not in allowed and "127.0.0.1" not in allowed):
        # stdio MCP is local-only; hosts other than loopback are rejected
        if ".." in binary:
            raise AppError("forbidden", "MCP binary path rejected")
    if allowed and not ({"localhost", "127.0.0.1"} & allowed):
        raise AppError("forbidden", "MCP host not allowlisted")
    proc = subprocess.run(
        cmd.split() + ["list"],
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )
    if proc.returncode != 0:
        raise AppError("unprocessable", "MCP list failed")
    return json.loads(proc.stdout or "[]")


def read_mcp_resource(name: str) -> str:
    root = Path(__file__).resolve().parents[3] / "scripts" / "demo_policies"
    path = (root / Path(name).name).resolve()
    if root.resolve() not in path.parents and path != root.resolve():
        if path.parent != root.resolve():
            raise AppError("forbidden", "MCP path not allowlisted")
    if not path.exists():
        raise AppError("not_found", "MCP resource not found", 404)
    return path.read_text(encoding="utf-8")
