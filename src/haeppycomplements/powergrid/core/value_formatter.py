"""PG-09. Resolve callbacks once, outside paint and sort loops."""
from .filters import fold
from .formatting import finite_number
from .validation import empty


def interpret(column, raw, key, report):
    if empty(raw):
        return None
    try:
        value = column.value_parser(raw) if column.value_parser else raw
        if column.type == "number":
            value = finite_number(value)
            if value is None:
                raise ValueError("Importe inválido")
        return value
    except Exception as exc:
        report(key, column.key, "value_parser", str(exc))
        return None


def formatted_cell(column, build, raw, value, key, report):
    original = "" if raw is None else str(raw)
    if value is None:
        return original, fold(original), None, None, None, None
    text, _, num, day, order = build(value)
    if column.display_formatter:
        try:
            text = str(column.display_formatter(value))
        except Exception as exc:
            report(key, column.key, "display_formatter", str(exc))
            text = original
    elif column.preserve_display:
        text = original
    if column.value_parser and column.type == "text":
        order = value
    if column.sort_key:
        try:
            order = column.sort_key(value)
            if empty(order):
                order = None
        except Exception as exc:
            report(key, column.key, "sort_key", str(exc))
            order = None
    return text, fold(text), num, day, order, value


def ordered(items, key, reverse, column, report):
    """Reject incompatible keys without leaving a partially sorted result."""
    try:
        return sorted(items, key=key, reverse=reverse)
    except Exception as exc:
        report(None, column, "sort_key", str(exc))
        return list(items)
