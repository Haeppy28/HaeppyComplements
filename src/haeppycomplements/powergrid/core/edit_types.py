"""Public, immutable snapshots of edits and validation failures."""
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class CellChange:
    row_key: Any
    column: str
    original_value: Any
    current_value: Any


@dataclass(frozen=True)
class ValidationError:
    row_key: Any
    column: str
    value: Any
    code: str
    message: str
