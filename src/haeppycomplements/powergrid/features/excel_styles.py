"""Translate the active palette into reusable workbook styles."""
from functools import lru_cache

from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from PySide6.QtGui import QColor


def rgb(value):
    return QColor(value).name()[1:].upper()


@lru_cache(maxsize=1024)
def styles(name, size, fg, bg, bold, italic, underline, strike, align, border):
    return (Font(name=name, size=size, color=rgb(fg), bold=bold, italic=italic,
                 underline="single" if underline else None, strike=strike),
            PatternFill("solid", fgColor=rgb(bg)),
            Alignment(horizontal=align, vertical="center"),
            Border(bottom=Side(style="thin", color=rgb(border))))


def paint(cell, t, bg, fg, align="left", bold=False, fmt=None, border=None, size=None):
    unit = t["font_size"].strip()
    points = float(unit.rstrip("ptx")) * (.75 if unit.endswith("px") else 1)
    name = getattr(fmt, "font_family", None) or t["font_family"].strip('"\'')
    if fmt:
        fg, bg = fmt.foreground or fg, fmt.background or bg
        if fmt.bold is not None:
            bold = fmt.bold
    cell.font, cell.fill, cell.alignment, cell.border = styles(
        name, size or points, fg, bg, bold, bool(getattr(fmt, "italic", False)),
        bool(getattr(fmt, "underline", False)), bool(getattr(fmt, "strikeout", False)),
        align, border or t["border"])


def literal(cell, value):
    cell.value = value
    if isinstance(value, str):
        cell.data_type = "s"
