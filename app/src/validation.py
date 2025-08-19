from __future__ import annotations
from typing import Any, Dict, List

_REQUIRED_DB = ["host", "port"]

def validate_payload(payload: Dict[str, Any]) -> List[str]:
    errors: List[str] = []

    v = payload.get("version")
    if v is not None:
        if not isinstance(v, int) or v < 1:
            errors.append("'version' must be a positive integer if provided")

    db = payload.get("database")
    if not isinstance(db, dict):
        errors.append("'database' section is required and must be an object")
    else:
        for key in _REQUIRED_DB:
            if key not in db:
                errors.append(f"'database.{key}' is required")
        port = db.get("port")
        if port is not None and not isinstance(port, int):
            errors.append("'database.port' must be an integer")

    return errors
