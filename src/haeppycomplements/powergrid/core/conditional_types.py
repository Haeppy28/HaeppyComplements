"""Immutable configuration shared by PowerGrid and the rule engine."""
from dataclasses import dataclass
from typing import Any, Callable, Optional


@dataclass(frozen=True)
class ConditionalStyle:
    """None inherits the next matching style or the column default."""

    foreground: Optional[str] = None
    background: Optional[str] = None
    bold: Optional[bool] = None
    italic: Optional[bool] = None
    underline: Optional[bool] = None
    strikeout: Optional[bool] = None


@dataclass(frozen=True)
class ConditionalRule:
    """Evaluate a raw source column. A custom predicate receives (value, row)."""

    name: str
    column: str
    operator: str
    value: Any = None
    style: ConditionalStyle = ConditionalStyle()
    compare_column: Optional[str] = None
    condition: Optional[Callable] = None
    target: str = "cell"
    priority: int = 0
    enabled: bool = True
    stop_if_true: bool = False
