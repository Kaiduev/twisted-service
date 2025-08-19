from __future__ import annotations
from typing import Any, Dict
from jinja2 import Template

def _render_value(val: Any, ctx: Dict[str, Any]) -> Any:
    if isinstance(val, str):
        return Template(val).render(**ctx)
    if isinstance(val, list):
        return [_render_value(v, ctx) for v in val]
    if isinstance(val, dict):
        return {k: _render_value(v, ctx) for k, v in val.items()}
    return val

def render_payload(payload: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
    return _render_value(payload, context)
