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
from typing import Optional
from openpyxl import Workbook
from ..core.formatting import parse_datetime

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


def _cell_value(grid, src: int, col: int, cdef):
    """Return ``(value, number_format, horizontal_alignment)`` of a cell."""
    model = grid.model
    cache = model.cache(col)
    raw = model.get_raw_value(src, col)
    if grid.config.value_mode == "raw":
        return raw, None, cdef.effective_alignment
    if grid.config.value_mode == "display":
        text = cache.display[src] or cdef.empty_text
        if cdef.type == "checkbox":
            text = "Verdadero" if raw else "Falso"
        return text, None, cdef.effective_alignment
    if cdef.custom_values:
        raw = model.interpreted(src, col)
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
    if cdef.custom_values and raw is not None:
        return raw, None, cdef.effective_alignment
    return cache.display[src], None, cdef.effective_alignment


def _write_rows(ws, snap, stop, progress):
    from openpyxl.cell import WriteOnlyCell
    from .excel_styles import paint, literal
    from .excel_headers import headers
    from .excel_groups import layout, aggregate
    from .excel_conditional import add_rules

    stream = ws.parent.write_only
    first = headers(ws, snap)
    rows, ranges, spans = layout(snap, first)
    if len(rows) + first - 1 > 1048576:
        raise ValueError("La exportación supera el límite de filas de Excel")
    native = add_rules(ws, snap, ranges)
    t = snap.tokens
    columns = [(snap._key_index[k], snap.columns[snap._key_index[k]]) for k in snap.keys]
    progress(0, len(rows))
    for n, (kind, src) in enumerate(rows, first):
        if stop.is_set():
            return
        if kind == "data":
            bg = t["zebra"] if snap.zebra and (n-first) % 2 else t["surface"]
            output = []
            for i, (j, col) in enumerate(columns, 1):
                cell = WriteOnlyCell(ws) if stream else ws.cell(n, i)
                value, number, align = _cell_value(snap, src, j, col)
                literal(cell, value)
                if number:
                    cell.number_format = number
                fmt = None if j in native else snap.conditional.resolve(snap.model, src, j)
                paint(cell, t, bg, t["text"], align, fmt=fmt)
                if stream:
                    output.append(cell)
            if stream:
                ws.append(output)
        else:
            aggregate(ws, snap, n, kind, src, ranges, spans)
        done = n-first+1
        if done % 250 == 0 or done == len(rows):
            progress(done, len(rows))


def write_book(snap, path, stop, progress):
    if stop.is_set():
        return
    if len(snap.keys) > 16384 or len(snap.records) >= 1048576:
        raise ValueError("La exportación supera los límites de una hoja de Excel")
    snap.prepare()
    stream = len(snap.records) >= 2000
    wb = Workbook(write_only=stream)
    ws = wb.create_sheet() if stream else wb.active
    ws.title = snap.config.sheet_name
    ws.sheet_view.showGridLines = False
    try:
        _write_rows(ws, snap, stop, progress)
    finally:
        # Saving also closes the streaming XML writer and releases its spool.
        # Cancelled or failed jobs never publish the temporary workbook.
        if stream or (not stop.is_set() and sys.exc_info()[0] is None):
            wb.save(path)
        snap.model = None


def export_table_to_excel(grid, path, config=None):
    from tempfile import NamedTemporaryFile
    from threading import Event
    from ..core.excel_snapshot import ExcelSnapshot
    from ..core.excel_types import LEGACY

    snap = ExcelSnapshot(grid, config or LEGACY)
    if snap.external:
        raise ValueError("Utiliza export_excel_async para consultar al proveedor")
    with NamedTemporaryFile(dir=os.path.dirname(os.path.abspath(path)), suffix=".xlsx", delete=False) as f:
        temp = f.name
    try:
        write_book(snap, temp, Event(), grid.exportProgress.emit)
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)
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
