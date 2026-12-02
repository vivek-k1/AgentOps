"""Allowlisted stdio MCP-style helper: list/read demo policy files. Not a full MCP SDK server."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "demo_policies"


def main() -> None:
    args = sys.argv[1:]
    if not args or args[0] == "list":
        print(json.dumps([{"uri": f"file://{p.name}", "name": p.name} for p in ROOT.glob("*")]))
        return
    if args[0] == "read" and len(args) > 1:
        path = (ROOT / Path(args[1]).name).resolve()
        if path.parent != ROOT.resolve():
            print("forbidden", file=sys.stderr)
            sys.exit(1)
        print(path.read_text(encoding="utf-8"))
        return
    sys.exit(2)


if __name__ == "__main__":
    main()
