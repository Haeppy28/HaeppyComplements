"""Public configuration and snapshots for grouped PowerGrid rows."""
from dataclasses import dataclass, field
from typing import Any, Callable, Optional, Sequence, Union

from PySide6.QtGui import QIcon


@dataclass(frozen=True)
class GroupStyle:
    background: Optional[str] = None
    foreground: Optional[str] = None
    icon_color: Optional[str] = None
    count_color: Optional[str] = None
    subtotal_color: Optional[str] = None
    bold: bool = True
    italic: bool = False
    font_size: int = 15
    height: int = 38
    border_color: Optional[str] = None


@dataclass(frozen=True)
class GroupLevel:
    column: str
    title: Optional[str] = None
    expanded: Optional[bool] = None
    order: str = "source"
    show_count: Optional[bool] = None
    show_subtotals: Optional[bool] = None
    subtotal_position: Optional[str] = None
    subtotals: Optional[dict] = None
    style: Optional[GroupStyle] = None
    label_formatter: Optional[Callable] = None
    empty_text: str = "(Vacío)"


@dataclass(frozen=True)
class GroupConfig:
    levels: Sequence[Union[str, GroupLevel]] = ()
    expanded: bool = True
    show_count: bool = True
    show_subtotals: bool = True
    subtotal_position: str = "header"
    show_group_columns: bool = True
    indent: int = 18
    expanded_icon: Optional[QIcon] = None
    collapsed_icon: Optional[QIcon] = None
    subtotals: dict = field(default_factory=dict)
    style: Optional[GroupStyle] = None
    count_formatter: Optional[Callable] = None


@dataclass(frozen=True)
class GroupInfo:
    path: tuple
    level: int
    column: str
    value: Any
    count: int
    expanded: bool
    subtotals: dict
    parent_path: tuple
    has_children: bool
