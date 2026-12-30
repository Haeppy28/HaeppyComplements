from dataclasses import dataclass
from typing import Any


@dataclass
class HighlightStyle:
    background: str = "#cce4ff"
    color: str = "#123e88"
    bold: bool = False
    italic: bool = False
    underline: bool = False


@dataclass
class TreeStyle:
    background: str = "white"
    text: str = "#193453"
    selected_text: str = "#174fae"
    selection: str = "#e9f1ff"
    hover: str = "#f4f8fe"
    accent: str = "#2563eb"
    input_border: str = "#b5c5da"
    input_bg: str = "#ffffff"
    accent_text: str = "#ffffff"
    font_family: str = ""
    font_size: int = 15
    row_height: int = 36
    indent: int = 24
    count_background: str = "#dceaff"
    count_text: str = "#2259b4"
    scrollbar: str = "#bdcde1"
    drop_indicator: str = "#2563eb"
    expand_icon: Any = None
    collapse_icon: Any = None
