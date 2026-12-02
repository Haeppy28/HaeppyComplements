"""Summary operations over the visible rows (computed from the model caches)."""

import datetime as _dt
from html import escape
from typing import List, Optional

from ..core.formatting import format_date, format_number, get_number_format

SUMMARY_OPS = ("count", "distinct", "sum", "avg", "min", "max")

# Label shown in the bar cell: "<label> <b>value</b>".
BAR_LABELS = {
    "count": "Recuento", "distinct": "Distintos", "sum": "Suma",
    "avg": "Promedio", "min": "Mín", "max": "Máx",
}
# Text of the options in the summary menu.
MENU_LABELS = {
    "count": "Recuento", "distinct": "Recuento de distintos", "sum": "Suma",
    "avg": "Promedio", "min": "Mínimo", "max": "Máximo",
}
NUMBERS_ONLY_HINT = "Suma y Promedio: solo números"
NO_VALUE = "—"


def allowed_ops(col_type: str) -> List[str]:
    """Operations that make sense for a column type."""
    if col_type == "checkbox":
        return ["count"]
    if col_type == "number":
        return list(SUMMARY_OPS)
    return ["count", "distinct", "min", "max"]


def _count_text(n: int) -> str:
    return format_number(n, "#,##0")


def _nonempty(cdef, cache, rows) -> List[int]:
    if cdef.type == "checkbox":
        marks = cache.sort
        return [r for r in rows if marks[r] == 1]
    display = cache.display
    return [r for r in rows if display[r] != ""]


def compute_summary(op: str, cdef, cache, rows, total_rows: int,
                    filtered: bool) -> str:
    """Formatted value of ``op`` over ``rows`` (source row indexes).

    ``filtered`` is True when filters are active: the count then reads
    ``"2 de 5"`` (visible of total non-empty cells).
    """
    if op == "count":
        n = len(_nonempty(cdef, cache, rows))
        if filtered:
            total = len(_nonempty(cdef, cache, range(total_rows)))
            return f"{_count_text(n)} de {_count_text(total)}"
        return _count_text(n)
    if op == "distinct":
        display = cache.display
        return _count_text(len({display[r] for r in rows if display[r] != ""}))

    if cdef.type == "number":
        nums = [cache.num[r] for r in rows if cache.num[r] is not None]
        fmt = get_number_format(cdef.effective_format)
        if op == "sum":
            return fmt.format(sum(nums))
        if not nums:
            return NO_VALUE
        if op == "avg":
            return fmt.format(sum(nums) / len(nums))
        return fmt.format(min(nums) if op == "min" else max(nums))

    if cdef.type in ("date", "datetime"):
        days = [cache.day[r] for r in rows if cache.day[r] is not None]
        if not days:
            return NO_VALUE
        d = _dt.date.fromordinal(min(days) if op == "min" else max(days))
        return format_date(d, "dd/MM/yyyy")

    present = [r for r in rows if cache.folded[r] != ""]
    if not present:
        return NO_VALUE
    pick = min if op == "min" else max
    return cache.display[pick(present, key=cache.folded.__getitem__)]


def format_cell_html(op: Optional[str], value: str) -> str:
    """Rich text of a summary cell."""
    if not op:
        return ""
    return f"{BAR_LABELS[op]} <b>{escape(value)}</b>"
