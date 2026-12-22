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
    if cdef.type == "number" and cdef.custom_values:
        return [r for r in rows if cache.num[r] is not None]
    if cdef.type == "checkbox":
        marks = cache.parsed if cdef.custom_values else cache.sort
        return [r for r in rows if marks[r] == 1]
    display = cache.display
    return [r for r in rows if display[r] != ""]


def compute_summary(op: str, cdef, cache, rows, total_rows: int,
                    filtered: bool) -> str:
    """Formatted value of ``op`` over ``rows`` (source row indexes).

    ``filtered`` is True when filters are active: the count then reads
    ``"2 de 5"`` (visible of total non-empty cells).
    """
    value = raw_summary(op, cdef, cache, rows)
    if op == "count" and filtered:
        total = len(_nonempty(cdef, cache, range(total_rows)))
        return f"{_count_text(value)} de {_count_text(total)}"
    return format_summary(op, cdef, value)


def format_summary(op, cdef, value):
    if value is None:
        return NO_VALUE
    if op in ("count", "distinct"):
        return _count_text(value)
    if cdef.type == "number":
        return get_number_format(cdef.effective_format).format(value)
    if cdef.type in ("date", "datetime"):
        return format_date(value, "dd/MM/yyyy")
    return str(value)


def raw_summary(op, cdef, cache, rows):
    """Compute from leaf records so averages and distinct counts compose correctly."""
    if cdef.custom_values and cdef.type == "number" and op == "distinct":
        return len({cache.num[r] for r in rows if cache.num[r] is not None})
    if op == "count":
        return len(_nonempty(cdef, cache, rows))
    if op == "distinct":
        return len({cache.display[r] for r in rows if cache.display[r] != ""})
    pick = min if op == "min" else max
    if cdef.type == "number":
        nums = [cache.num[r] for r in rows if cache.num[r] is not None]
        if op == "sum":
            return sum(nums)
        if not nums:
            return None
        return sum(nums) / len(nums) if op == "avg" else pick(nums)
    if cdef.type in ("date", "datetime"):
        days = [cache.day[r] for r in rows if cache.day[r] is not None]
        return _dt.date.fromordinal(pick(days)) if days else None
    present = [r for r in rows if cache.folded[r] != ""]
    return cache.display[pick(present, key=cache.folded.__getitem__)] if present else None


def format_cell_html(op: Optional[str], value: str) -> str:
    """Rich text of a summary cell."""
    if not op:
        return ""
    return f"{BAR_LABELS[op]} <b>{escape(value)}</b>"


def page_summary(grid, key, col, operation):
    manager = grid._paging
    definition = grid.column_def(key)
    if manager.config.summary_scope == "filtered":
        if manager.external:
            value = manager.summaries.get(key)
            return value if isinstance(value, str) else format_summary(operation, definition, value)
        rows = manager.all_rows
    else:
        rows = grid.proxy.source_rows()
        if manager.external:
            return compute_summary(operation, definition, grid.model.cache(col), rows,
                                   grid.row_count(), grid.proxy.has_active_filters())
    return format_summary(operation, definition, raw_summary(operation, definition,
                                                             grid.model.cache(col), rows))
