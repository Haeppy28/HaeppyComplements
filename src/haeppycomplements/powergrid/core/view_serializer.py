"""Validate external views before replacing any in-memory state."""
import json
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID
from copy import deepcopy

from .column_def import SUMMARY_OPS
from .filters import OPERATOR_CODES
from .view_types import PowerView


def _require(ok, field):
    if not ok:
        raise ValueError(f"Invalid view field: {field}")


def valid_id(key):
    return type(key) is int or (isinstance(key, str) and bool(key.strip()))


def _json_object(value, field):
    _require(isinstance(value, dict) and all(isinstance(k, str) for k in value), field)


def check_state(state):
    _json_object(state, "state")
    version = state.get("version")
    _require(type(version) is int and version in (2, 3, 4, 5, 6, 7), "version")
    columns = state.get("columns")
    _require(isinstance(columns, list), "columns")
    seen = set()
    for item in columns:
        _json_object(item, "column")
        key = item.get("key")
        _require(isinstance(key, str) and key not in seen, "column.key")
        seen.add(key)
        _require(type(item.get("visible")) is bool, "column.visible")
        width = item.get("width")
        _require(type(width) is int and 0 <= width <= 2147483647, "column.width")
    sort = state.get("sort")
    if sort is not None:
        _json_object(sort, "sort")
        _require(isinstance(sort.get("key"), str) and sort.get("order") in ("asc", "desc"), "sort")
    for name in ("filters_visible", "summary_visible"):
        _require(type(state.get(name, False)) is bool, name)
    from .summary_types import decode_calculations
    decode_calculations(state.get("summary_calculations", {}))
    summary = state.get("summary", {})
    _json_object(summary, "summary")
    _require(all(op in SUMMARY_OPS for op in summary.values()), "summary")
    if version == 7:
        paging = state.get("paging")
        _json_object(paging, "paging")
        _require(set(paging) == {"mode", "page_size", "summary_scope"}, "paging fields")
        _require(paging["mode"] in ("paged", "infinite", "load_more"), "paging.mode")
        _require(type(paging["page_size"]) is int and paging["page_size"] > 0, "paging.page_size")
        _require(paging["summary_scope"] in ("current", "filtered"), "paging.summary_scope")
    if version == 6 or (version == 7 and "headers" in state):
        headers = state.get("headers")
        _json_object(headers, "headers")
        _require(type(headers.get("visible")) is bool, "headers.visible")
        _require(type(headers.get("levels")) is int and headers["levels"] > 0, "headers.levels")
    if version == 5 or (version >= 6 and "frozen_count" in state):
        count = state.get("frozen_count")
        _require(type(count) is int and 0 < count < len(seen), "frozen_count")
    if version == 4 or (version >= 5 and "grouping" in state):
        check_grouping(state.get("grouping"))
    if version >= 3:
        filters = state.get("filters")
        _json_object(filters, "filters")
        for item in filters.values():
            _json_object(item, "filter")
            _require(item.get("operator", "eq") in OPERATOR_CODES, "filter.operator")
            _require(isinstance(item.get("text", ""), str), "filter.text")
            _require(item.get("checkbox") is None or type(item["checkbox"]) is bool, "filter.checkbox")
            values = item.get("values")
            _require(values is None or (isinstance(values, list) and
                     all(isinstance(v, str) for v in values)), "filter.values")


def checked_view(view, *, stored=False) -> PowerView:
    _json_object(view, "view")
    key = view.get("id")
    _require(valid_id(key) or (not stored and key is None), "id")
    name = view.get("name")
    _require(isinstance(name, str) and name.strip(), "name")
    default = view.get("default", False)
    _require(type(default) is bool, "default")
    state = view.get("state")
    check_state(state)
    json.dumps(state, allow_nan=False)
    return PowerView(id=key, name=name.strip(), default=default, state=deepcopy(state))


def validate_view(view):
    try:
        checked_view(view)
    except (TypeError, ValueError):
        return False
    return True


def view_to_json(view):
    return json.dumps(checked_view(view), ensure_ascii=False, allow_nan=False)


def view_from_json(text):
    return checked_view(json.loads(text))


_PATH_TYPES = {"date": date.fromisoformat, "datetime": datetime.fromisoformat,
               "Decimal": Decimal, "UUID": UUID}


def encode_key(value):
    kind = type(value).__name__
    if kind in _PATH_TYPES:
        return {"type": kind, "value": str(value)}
    if isinstance(value, tuple):
        return {"type": "tuple", "value": [encode_key(v) for v in value]}
    return value if value is None or type(value) in (str, int, float, bool) else str(value)


def decode_key(item):
    if not isinstance(item, dict):
        _require(item is None or type(item) in (str, int, float, bool), "group.key")
        return item
    kind, value = item.get("type"), item.get("value")
    if kind == "tuple" and isinstance(value, list):
        return tuple(decode_key(v) for v in value)
    _require(kind in _PATH_TYPES and isinstance(value, str), "group.key")
    try:
        return _PATH_TYPES[kind](value)
    except ArithmeticError as exc:
        raise ValueError("Invalid group key") from exc


def check_grouping(config):
    _json_object(config, "grouping")
    levels = config.get("levels")
    _require(isinstance(levels, list) and levels, "grouping.levels")
    _require(type(config.get("indent", 18)) is int and 0 <= config.get("indent", 18) <= 10000,
             "grouping.indent")
    seen = set()
    for level in levels:
        _json_object(level, "level")
        key = level.get("column")
        _require(isinstance(key, str) and key not in seen, "level.column")
        seen.add(key)
        _require(level.get("order", "source") in ("source", "asc", "desc"), "level.order")
        _require(isinstance(level.get("empty_text", ""), str), "level.empty_text")
        _require(level.get("title") is None or isinstance(level["title"], str), "level.title")
    for entry in [config, *levels]:
        for key in ("expanded", "show_count", "show_subtotals", "show_group_columns"):
            _require(key not in entry or type(entry[key]) is bool, key)
        _require(entry.get("subtotal_position", "header") in ("header", "footer", "both"),
                 "subtotal_position")
        ops = entry.get("subtotals", {})
        _json_object(ops, "subtotals")
        for op in ops.values():
            _require(isinstance(op, str) and (op in SUMMARY_OPS or op.startswith("custom:")), "subtotal")
    exceptions = config.get("expansion", [])
    _require(isinstance(exceptions, list), "expansion")
    for change in exceptions:
        _json_object(change, "expansion")
        path = change.get("path")
        _require(isinstance(path, list) and 0 < len(path) <= len(levels)
                 and type(change.get("expanded")) is bool, "expansion.path")
        for value in path:
            decode_key(value)
