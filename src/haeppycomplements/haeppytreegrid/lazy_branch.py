from dataclasses import dataclass, field
from .lazy_types import TreeLoadState as State


@dataclass
class Branch:
    state: State = State.UNLOADED
    total: int = None
    more: bool = True
    error: str = ""
    request: object = None
    retry: tuple = None
    touched: int = 0
    managed: bool = False
    blocks: list = field(default_factory=list)
