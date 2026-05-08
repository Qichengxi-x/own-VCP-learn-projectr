"""Serialize digital-oracle dataclasses / tuples to JSON-compatible dicts."""
from __future__ import annotations

import dataclasses
import datetime
from typing import Any


def to_json(obj: object) -> object:
    """Recursively convert a digital-oracle result into JSON-safe Python objects.

    Supports:
    - @dataclass → dict
    - tuple / list → list (recursive)
    - dict → dict (recursive values)
    - datetime → ISO string
    - Primitive types passthrough
    """
    if obj is None:
        return None
    if isinstance(obj, bool):
        return obj
    if isinstance(obj, (int, float, str)):
        return obj
    if isinstance(obj, datetime.datetime):
        return obj.isoformat()
    if isinstance(obj, (list, tuple)):
        return [to_json(item) for item in obj]
    if isinstance(obj, dict):
        return {str(k): to_json(v) for k, v in obj.items()}
    if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
        result: dict[str, Any] = {}
        for field in dataclasses.fields(obj):
            value = getattr(obj, field.name)
            result[field.name] = to_json(value)
        return result

    # Fallback — coerce to string
    return str(obj)