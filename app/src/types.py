from __future__ import annotations
from typing import Any, Dict, TypedDict

class ConfigPayload(TypedDict, total=False):
    version: int
    database: Dict[str, Any]
    features: Dict[str, Any]

JSON = Dict[str, Any]

class HistoryItem(TypedDict):
    version: int
    created_at: str
