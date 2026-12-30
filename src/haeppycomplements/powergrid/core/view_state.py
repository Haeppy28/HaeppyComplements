"""Save and restore the user's view of a PowerGrid (columns, sort, summary).

The state is a plain JSON-serializable ``dict``::

    {"version": 2,
     "columns": [{"key": k, "visible": bool, "width": int}, ...],   # visual order
     "sort": {"key": k, "order": "asc" | "desc"} | None,
     "summary": {key: op},
     "filters_visible": bool, "summary_visible": bool}

Version 3 adds filters, version 4 grouping, and version 5 a frozen prefix
with optional grouping. Version 6 adds header preferences and version 7 paging preferences. Restoring never raises: unknown keys are
ignored, columns missing from the state keep their default position and
visibility, and bad values are skipped with a logged warning.
"""

import logging
from contextlib import nullcontext
from uuid import uuid4
from typing import Any, Dict, List

from .column_def import SUMMARY_OPS
from .view_serializer import check_state, encode_key, decode_key
from .group_types import GroupConfig, GroupLevel
from .group_engine import normalize

log = logging.getLogger("haeppycomplements.powergrid")

STATE_VERSION = 2


def save_state(grid, include_filters=False) -> Dict[str, Any]:
    """Return the JSON-serializable view state of ``grid``."""
    sort = grid.sort_state()
    state = {
        "version": 3 if include_filters else STATE_VERSION,
        "columns": [
            {"key": key, "visible": grid.column_visible(key), "width": grid.column_width(key)}
            for key in grid.visual_order()
        ],
        "sort": {"key": sort[0], "order": sort[1]} if sort else None,
        "summary": {key: op for key in grid.column_keys()
                    for op in [grid.summary_op(key)] if op},
        "filters_visible": grid.filters_visible(),
        "summary_visible": grid.summary_visible(),
    }
    if grid._calculations:
        state["summary_calculations"] = grid._save_calculations()
    if include_filters:
        state["filters"] = _filters(grid)
        if grid.is_grouped():
            state["version"] = 4
            state["grouping"] = _group_state(grid)
            for column in state["columns"]:
                if column["key"] in grid._group_hidden:
                    column["visible"] = True
        if grid.frozen_count():
            state["version"] = 5
            state["frozen_count"] = grid.frozen_count()
        if grid._header_engine:
            config = grid._header_engine.config
            state["version"] = 6
            state["headers"] = {"levels": config.levels, "visible": config.visible}
        paging = grid.get_paging()
        if paging.mode != "none":
            state["version"] = 7
            state["paging"] = dict(mode=paging.mode, page_size=paging.page_size,
                                   summary_scope=paging.summary_scope)
    return state


def _filters(grid):
    filters = {}
    for col, key in enumerate(grid.column_keys()):
        op, text = grid.filter_of(key)
        values = grid.proxy.get_value_filter(col)
        checked = grid.proxy.get_checkbox_filter(col)
        editor = grid.header.editor(col)
        if editor is not None and editor.combo is not None:
            text = ""
            if checked is None:
                checked = editor.check_state()
        elif editor is None and grid.proxy.get_text_filter(col) is not None:
            compiled = grid.proxy.get_text_filter(col)
            op, text = compiled.operator, compiled.text
        if (text or checked is not None or values is not None
                or (op != grid.column_def(key).filter_operator and
                    (editor is None or editor.combo is None))):
            filters[key] = {"operator": op, "text": text,
                            "values": sorted(values) if values is not None else None,
                            "checkbox": checked}
    return filters


def _restore_filters(grid, filters):
    grid._filter_timer.stop()
    grid._pending_filter_cols.clear()
    grid._manual_filters.clear()
    grid.proxy.clear_all_filters()
    for col, key in enumerate(grid.column_keys()):
        item = filters.get(key, {})
        op = item.get("operator", grid.column_def(key).filter_operator)
        text = item.get("text", "")
        editor = grid.header.editor(col)
        checked = item.get("checkbox")
        if editor is not None:
            editor.clear()
            if editor.combo is not None:
                editor.set_check_state(checked)
            else:
                editor.set_operator(op)
                editor.set_text(text)
            if text or checked is not None:
                grid._apply_filter(col, emit=False)
        elif item:
            grid._manual_filters[col] = (op, text)
            if text:
                grid.proxy.set_text_filter(col, op, text)
            if checked is not None:
                grid.proxy.set_checkbox_filter(col, checked)
        if item.get("values") is not None:
            grid.proxy.set_value_filter(col, item["values"])


def _merged_order(grid, entries: List[dict]) -> List[str]:
    """State order, with the columns missing from it at their default index."""
    known = set(grid.column_keys())
    order: List[str] = []
    for entry in entries:
        key = entry.get("key")
        if isinstance(key, str) and key in known and key not in order:
            order.append(key)
    for default_index, key in enumerate(grid.column_keys()):
        if key not in order:
            order.insert(min(default_index, len(order)), key)
    return order


def restore_state(grid, state) -> None:
    """Apply a state produced by :func:`save_state`; never raises."""
    if not isinstance(state, dict):
        log.warning("restore_state: expected a dict, got %s", type(state).__name__)
        return
    try:
        _restore(grid, state)
    except Exception:  # defensive: a bad state must never break the host app
        log.warning("restore_state: could not apply the state", exc_info=True)


def _restore(grid, state: dict, *, notify=True) -> None:
    if state.get("version") in (3, 4, 5, 6, 7):
        check_state(state)
    grouping = _read_groups(grid, state["grouping"]) if state.get("version") in (4, 5, 6, 7) and "grouping" in state else None
    batch = grid.proxy.batch_refresh() if state.get("version") in (3, 4, 5, 6, 7) else nullcontext()
    with grid.silent_state(), batch:
        if state.get("version") in (3, 4, 5, 6, 7):
            if grid.is_grouped():
                grid.clear_grouping()
            _restore_filters(grid, state["filters"])
        entries = state.get("columns")
        if isinstance(entries, list):
            entries = [e for e in entries if isinstance(e, dict)]
            by_key = {e.get("key"): e for e in entries}
            for index, key in enumerate(_merged_order(grid, entries)):
                grid.move_column(key, index)
            for key in grid.column_keys():
                entry = by_key.get(key)
                if entry is None:
                    continue
                visible = entry.get("visible")
                if isinstance(visible, bool):
                    grid.set_column_visible(key, visible)
                width = entry.get("width")
                if isinstance(width, int) and not isinstance(width, bool) and width > 0:
                    grid.set_column_width(key, width)
        elif "columns" in state:
            log.warning("restore_state: ignoring malformed 'columns'")

        if "sort" in state:
            sort = state["sort"]
            if sort is None:
                grid.sort_by("", None)
            elif (isinstance(sort, dict) and sort.get("key") in grid.column_keys()
                  and sort.get("order") in ("asc", "desc")):
                grid.sort_by(sort["key"], sort["order"])
            else:
                log.warning("restore_state: ignoring malformed 'sort'")

        summary = state.get("summary")
        if isinstance(summary, dict):
            for key in grid.column_keys():
                op = summary.get(key)
                grid.set_summary(key, op if op in SUMMARY_OPS else None)
        elif "summary" in state:
            log.warning("restore_state: ignoring malformed 'summary'")

        if isinstance(state.get("filters_visible"), bool):
            grid.set_filters_visible(state["filters_visible"])
        if isinstance(summary, dict):
            try:
                grid._restore_calculations(state.get("summary_calculations", {}))
            except ValueError:
                log.warning("Ignoring malformed summary_calculations")
        if isinstance(state.get("summary_visible"), bool):
            grid.set_summary_visible(state["summary_visible"])
    if grouping is not None:
        with grid.silent_state():
            grid._configure_groups(*grouping)
    with grid.silent_state():
        if state.get("version") in (3, 4, 5, 6, 7):
            grid._sync_frozen(state.get("frozen_count", 0) if state["version"] >= 5 else 0)
            if state["version"] >= 6 and "headers" in state and grid._header_engine:
                grid._restore_header_preferences(state["headers"])
            if state["version"] == 7:
                from dataclasses import replace
                config = replace(grid.get_paging(), **state["paging"])
                if grid._paging is None:
                    grid.set_paging(config)
                else:
                    grid._paging.configure(config, restore=True)
            elif grid.get_paging().mode != "none":
                grid._paging.configure(grid.get_paging(), restore=True)
        else:
            grid._sync_frozen()
    if notify and state.get("version") in (3, 4, 5, 6, 7):
        grid.filtersChanged.emit()


_GROUP_OPTIONS = ("expanded", "show_count", "show_subtotals", "subtotal_position")


def _group_state(grid):
    engine = grid._groups

    def options(item, fields):
        data = {k: getattr(item, k) for k in fields if getattr(item, k) is not None}
        if item.subtotals is not None:
            ops = {}
            for key, op in item.subtotals.items():
                if callable(op):
                    name = next((n for n, fn in grid._group_functions.items() if fn is op), None)
                    if name is None:
                        name = f"local-{uuid4()}"
                        grid._group_functions[name] = op
                    op = "custom:" + name
                ops[key] = op
            data["subtotals"] = ops
        return data

    config = options(engine.config, (*_GROUP_OPTIONS, "indent", "show_group_columns"))
    config["levels"] = [options(level, (*_GROUP_OPTIONS, "column", "title", "order", "empty_text"))
                        for level in engine.config.levels]
    config["expansion"] = [{"path": [encode_key(k) for k in path], "expanded": flag}
                           for path, flag in sorted(engine.overrides.items(), key=lambda p: repr(p[0]))]
    return config


def _read_groups(grid, data):
    def options(entry, fields):
        result = {k: entry[k] for k in fields if k in entry}
        if "subtotals" in entry:
            ops = {}
            for key, op in entry["subtotals"].items():
                if key not in grid.column_keys():
                    continue
                if op.startswith("custom:"):
                    name = op[7:]
                    if name not in grid._group_functions:
                        raise ValueError(f"Unregistered subtotal: {name}")
                    op = grid._group_functions[name]
                ops[key] = op
            result["subtotals"] = ops
        return result

    runtime = grid._group_runtime
    levels = []
    for level in data["levels"]:
        key = level["column"]
        if key not in grid.column_keys():
            continue
        args = options(level, (*_GROUP_OPTIONS, "column", "title", "order", "empty_text"))
        original = grid._level_runtime.get(key)
        if original:
            args.update(style=original.style, label_formatter=original.label_formatter)
        levels.append(GroupLevel(**args))
    args = options(data, (*_GROUP_OPTIONS, "indent", "show_group_columns"))
    config = GroupConfig(levels=levels, style=runtime.style, expanded_icon=runtime.expanded_icon,
                         collapsed_icon=runtime.collapsed_icon, count_formatter=runtime.count_formatter,
                         **args)
    overrides = {}
    if len(levels) == len(data["levels"]):
        for item in data.get("expansion", []):
            overrides[tuple(decode_key(v) for v in item["path"])] = item["expanded"]
    return normalize(config, grid.model, grid._key_index), overrides
