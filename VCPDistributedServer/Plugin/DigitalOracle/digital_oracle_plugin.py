#!/usr/bin/env python3
"""VCP plugin entry point — wraps digital-oracle's market data providers.

Stdio protocol: reads JSON from stdin, writes JSON to stdout.
Logs go to stderr (never contaminate stdout).

Expected output format for VCP:
    {"status": "success", "result": {...}}
    {"status": "error", "error": "..."}
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

# ── Bootstrap: locate digital-oracle package ──────────────────────────
_DIGITAL_ORACLE_PATH = os.getenv(
    "DIGITAL_ORACLE_PATH",
    r"E:\vcp\digital-oracle",
)
if _DIGITAL_ORACLE_PATH:
    # dotenv may keep quotes around the value; strip them
    _DIGITAL_ORACLE_PATH = _DIGITAL_ORACLE_PATH.strip("\"'")
    _do_pkg = Path(_DIGITAL_ORACLE_PATH).resolve()
    if _do_pkg.exists():
        if str(_do_pkg) not in sys.path:
            sys.path.insert(0, str(_do_pkg))
        _parent = _do_pkg.parent
        if str(_parent) not in sys.path:
            sys.path.insert(0, str(_parent))
    else:
        print(
            f"[DigitalOracle] WARNING: DIGITAL_ORACLE_PATH not found: {_DIGITAL_ORACLE_PATH}",
            file=sys.stderr,
        )

# ── Plugin loop ───────────────────────────────────────────────────────
try:
    from wrapper.router import RouteError, route
except ImportError as exc:
    print(f"[DigitalOracle] Import error: {exc}", file=sys.stderr)
    print(f"[DigitalOracle] sys.path: {sys.path}", file=sys.stderr)
    sys.exit(1)


def _respond(status: str, payload: object) -> None:
    """Write a JSON payload to stdout and flush."""
    print(json.dumps({"status": status, **payload}, ensure_ascii=False), flush=True)


def main() -> None:
    print("[DigitalOracle] Plugin ready — waiting for stdin...", file=sys.stderr)

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue

        try:
            request = json.loads(line)
        except json.JSONDecodeError as exc:
            _respond("error", {"error": f"Invalid JSON: {exc}"})
            continue

        try:
            result = route(request)
            _respond("success", {"result": result})
        except RouteError as exc:
            _respond("error", {"error": str(exc)})
        except Exception as exc:
            print(f"[DigitalOracle] Unhandled error: {exc}", file=sys.stderr)
            _respond("error", {"error": f"Internal error: {exc}"})


if __name__ == "__main__":
    main()