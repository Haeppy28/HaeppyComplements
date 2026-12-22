"""JSON-compatible public view contract."""
from typing import Any, Dict, Optional, TypedDict, Union

ViewId = Union[int, str]


class PowerView(TypedDict):
    id: Optional[ViewId]
    name: str
    default: bool
    state: Dict[str, Any]
