"""Excel (.xlsx) export of the current PowerGrid view.

The file shows what the user sees: visible columns in visual order, filtered
rows in the current sort order, typed cells (numbers as numbers with an
equivalent Excel number format, dates as dates), a header styled with the
theme tokens, no gridlines and column widths close to the on-screen ones.
Requires ``openpyxl`` (optional dependency).
"""

import datetime as _dt
import os
import re
import sys
from typing import Dict, Optional

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from PySide6.QtGui import QColor

from ..core.formatting import parse_datetime

_FONT_SIZE = 10

_EXCEL_DATE_TOKEN_RE = re.compile(
    r"yyyy|yy|MMMM|MMM|MM|M|dddd|ddd|dd|d|HH|H|hh|h|mm|m|ss|s|AP|ap|A|a")
_EXCEL_DATE_MAP = {
    "yyyy": "YYYY", "yy": "YY", "MMMM": "MMMM", "MMM": "MMM", "MM": "MM", "M": "M",
    "dddd": "DDDD", "ddd": "DDD", "dd": "DD", "d": "D", "HH": "HH", "H": "H",
    "hh": "hh", "h": "h", "mm": "mm", "m": "m", "ss": "ss", "s": "s",
    "AP": "AM/PM", "ap": "AM/PM", "A": "AM/PM", "a": "AM/PM",
}


def _qt_date_format_to_excel(fmt: Optional[str]) -> Optional[str]:
    """Convert a Qt-style date pattern (``dd/MM/yyyy``) to an Excel code."""
    if not fmt:
        return None
    return _EXCEL_DATE_TOKEN_RE.sub(lambda m: _EXCEL_DATE_MAP[m.group(0)], fmt)


def _hex(token_value: Optional[str], default: str) -> str:
    color = QColor(token_value or default)
    if not color.isValid():
        color = QColor(default)
    return color.name()[1:].upper()


def _cell_value(grid, src: int, col: int, cdef):
    """Return ``(value, number_format, horizontal_alignment)`` of a cell."""
    model = grid.model
    cache = model.cache(col)
    raw = model.get_raw_value(src, col)
    if cdef.type == "checkbox":
        return ("Verdadero" if raw else "Falso"), None, "center"
    if cdef.type == "number":
        num = cache.num[src]
        if num is not None:
            return num, cdef.effective_format, "right"
        return cache.display[src], None, "right"
    if cdef.type in ("date", "datetime"):
        dt = parse_datetime(raw, cdef.effective_format)
        if dt is None:
            return cache.display[src], None, "left"
        fmt = _qt_date_format_to_excel(cdef.effective_format)
        if cdef.type == "date":
            return dt.date(), fmt, cdef.effective_alignment
        pure_date = isinstance(raw, _dt.date) and not isinstance(raw, _dt.datetime)
        if pure_date:
            return dt.date(), "DD/MM/YYYY", cdef.effective_alignment
        return dt, fmt, cdef.effective_alignment
    return cache.display[src], None, cdef.effective_alignment


def export_table_to_excel(grid, path: str) -> str:
    """Write the current view of ``grid`` to ``path`` and return the path."""
    tokens: Dict[str, str] = grid.tokens()
    header = grid.header
    model = grid.model
    columns = [header.logicalIndex(v) for v in range(header.count())
               if not header.isSectionHidden(header.logicalIndex(v))]
    rows = grid.proxy.source_rows()

    wb = Workbook()
    ws = wb.active
    ws.title = "Export"
    ws.sheet_view.showGridLines = False

    font_name = (tokens.get("font_family") or "Segoe UI").strip().strip('"\'')
    head_font = Font(name=font_name, size=_FONT_SIZE, bold=True,
                     color=_hex(tokens.get("header_text"), "#0f172a"))
    head_fill = PatternFill("solid", fgColor=_hex(tokens.get("header_bg"), "#f1f5f9"))
    head_border = Border(bottom=Side(style="thin", color=_hex(tokens.get("border"), "#e2e7ee")))
    data_font = Font(name=font_name, size=_FONT_SIZE,
                     color=_hex(tokens.get("text"), "#1d2230"))
    base_fill = PatternFill("solid", fgColor=_hex(tokens.get("surface"), "#ffffff"))
    zebra_fill = PatternFill("solid", fgColor=_hex(tokens.get("zebra"), "#fafbfc"))
    row_border = Border(bottom=Side(style="hair", color=_hex(tokens.get("border"), "#e2e7ee")))

    for i, col in enumerate(columns, start=1):
        cdef = model.get_column(col)
        cell = ws.cell(row=1, column=i, value=cdef.title)
        cell.font = head_font
        cell.fill = head_fill
        cell.border = head_border
        cell.alignment = Alignment(horizontal="left", vertical="center")

    for r, src in enumerate(rows, start=2):
        fill = zebra_fill if (grid.zebra and r % 2 == 1) else base_fill
        for i, col in enumerate(columns, start=1):
            cdef = model.get_column(col)
            value, number_format, align = _cell_value(grid, src, col, cdef)
            cell = ws.cell(row=r, column=i, value=value)
            cell.font = data_font
            cell.fill = fill
            cell.border = row_border
            cell.alignment = Alignment(horizontal=align, vertical="center")
            if number_format:
                cell.number_format = number_format

    for i, col in enumerate(columns, start=1):
        ws.column_dimensions[get_column_letter(i)].width = max(
            8.0, min(80.0, header.sectionSize(col) / 7.0))
    ws.freeze_panes = "A2"

    wb.save(path)
    return path


def open_excel_file(path: str):
    """Open the file with the system's default application."""
    if not path or not os.path.exists(path):
        return
    if os.name == "nt":
        os.startfile(path)  # type: ignore[attr-defined]
    else:
        import subprocess
        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", path])
