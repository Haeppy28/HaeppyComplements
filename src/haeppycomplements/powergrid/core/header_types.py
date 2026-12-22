"""Declarative column headers. Group levels are numbered from one at the top."""
from dataclasses import dataclass, field
from typing import Mapping, Optional, Sequence


@dataclass(frozen=True)
class HeaderStyle:
    background: Optional[str] = None
    foreground: Optional[str] = None
    font_family: Optional[str] = None
    font_size: Optional[int] = None
    bold: Optional[bool] = None
    italic: Optional[bool] = None
    alignment: Optional[str] = None
    bottom_border: Optional[str] = None


@dataclass(frozen=True)
class HeaderGroup:
    key: str
    title: str
    columns: Sequence[str] = ()
    children: Sequence["HeaderGroup"] = ()
    style: Optional[HeaderStyle] = None
    tooltip: str = ""


@dataclass(frozen=True)
class HeaderConfig:
    groups: Sequence[HeaderGroup]
    levels: Optional[int] = None
    heights: Mapping[int, int] = field(default_factory=dict)
    styles: Mapping[int, HeaderStyle] = field(default_factory=dict)
    visible: bool = True
