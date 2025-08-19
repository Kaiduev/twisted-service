from __future__ import annotations
from typing import Any, Dict, Optional, Tuple
from twisted.internet.defer import inlineCallbacks
from . import db
from .validation import validate_payload
from .templating import render_payload

@inlineCallbacks
def create_config(service: str, yaml_payload: str) -> Tuple[str, int]:
    import yaml
    try:
        data = yaml.safe_load(yaml_payload)
    except Exception as e:
        raise

    if not isinstance(data, dict):
        raise ValueError("YAML must be a mapping at top level")

    errors = validate_payload(data)
    if errors:
        raise ValueError("; ".join(errors))

    ver = data.get("version")
    stored_ver = yield db.insert_config(service, ver, data)
    return service, stored_ver

@inlineCallbacks
def fetch_config(service: str, version: Optional[int]) -> Optional[Tuple[int, Dict[str, Any]]]:
    res = yield db.get_config(service, version)
    return res

@inlineCallbacks
def fetch_history(service: str, limit: int = 50):
    items = yield db.get_history(service, limit)
    return items

def maybe_template(payload: Dict[str, Any], template_flag: bool, context: Dict[str, Any]) -> Dict[str, Any]:
    if not template_flag:
        return payload
    return render_payload(payload, context)
