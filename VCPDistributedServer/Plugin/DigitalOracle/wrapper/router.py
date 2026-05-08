"""Route VCP plugin requests to the appropriate handler."""
from __future__ import annotations

from typing import Any

from wrapper.handlers import handle_fear_greed
from wrapper.serializers import to_json


class RouteError(ValueError):
    """Raised when a command cannot be routed."""


# Default command when AI calls without an explicit 'command' field
# (Single-command plugins like SciCalculator work this way)
DEFAULT_COMMAND = "fear_greed"


def route(request: dict) -> dict:
    """Route a parsed JSON request to its handler and serialize the result.

    Supports:
    - Single command: AI sends tool_name only → we use DEFAULT_COMMAND
    - Explicit command: AI sends command field → we route accordingly
    - VCP batch commands (command1, command2...)
    """
    batch_commands = _extract_batch_commands(request)

    if batch_commands:
        results: dict[str, Any] = {}
        for idx, cmd in batch_commands:
            handler = _get_handler(cmd)
            params = _extract_params_for_batch(request, idx)
            try:
                raw_result = handler(params)
                results[f"result{idx}"] = to_json(raw_result)
            except Exception as exc:
                results[f"result{idx}"] = {
                    "status": "error",
                    "error": f"Command '{cmd}' failed: {exc}"
                }
        return results

    # Try explicit command first, fall back to default
    command = request.get("command") or DEFAULT_COMMAND
    handler = _get_handler(command)
    raw_result = handler(request)
    return to_json(raw_result)


def _extract_batch_commands(request: dict) -> list[tuple[int, str]]:
    """Extract ordered (index, command) pairs from a batch request."""
    commands: list[tuple[int, str]] = []
    for key, value in request.items():
        if key.startswith("command") and key != "command":
            suffix = key[len("command"):]
            if suffix.isdigit():
                commands.append((int(suffix), str(value)))
    commands.sort(key=lambda x: x[0])
    return commands


def _extract_params_for_batch(request: dict, idx: int) -> dict:
    """Extract parameters matching the given batch index."""
    params: dict[str, Any] = {}
    suffix = str(idx)
    for key, value in request.items():
        if key.endswith(suffix) and not key.startswith("command"):
            stripped = key[: -len(suffix)]
            params[stripped] = value
    # Also include shared non-suffixed keys
    for key, value in request.items():
        if key in ("command",):
            continue
        if not (any(key.endswith(str(i)) for i in range(1, 10)) and len(key) > 1 and key[:-1].isalpha()):
            params[key] = value
    return params


def _get_handler(command: str):
    """Return the handler function for a given command."""
    handlers = {
        "fear_greed": handle_fear_greed,
    }
    handler = handlers.get(command)
    if not handler:
        available = ", ".join(sorted(handlers.keys()))
        raise RouteError(
            f"Unknown command: '{command}'. "
            f"Available: {available}"
        )
    return handler