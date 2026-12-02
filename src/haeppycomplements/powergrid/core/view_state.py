"""Save and restore the user's view of a PowerGrid (columns, sort, summary).

The state is a plain JSON-serializable ``dict``::

    {"version": 2,
     "columns": [{"key": k, "visible": bool, "width": int}, ...],   # visual order
     "sort": {"key": k, "order": "asc" | "desc"} | None,
     "summary": {key: op},
     "filters_visible": bool, "summary_visible": bool}

Filter *values* are not saved.  Restoring never raises: unknown keys are
ignored, columns missing from the state keep their default position and
visibility, and bad values are skipped with a logged warning.
"""

import logging
from typing import Any, Dict, List

from .column_def import SUMMARY_OPS

log = logging.getLogger("haeppycomplements.powergrid")

STATE_VERSION = 2


def save_state(grid) -> Dict[str, Any]:
    """Return the JSON-serializable view state of ``grid``."""
    sort = grid.sort_state()
    return {
        "version": STATE_VERSION,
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


def _restore(grid, state: dict) -> None:
    with grid.silent_state():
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
        if isinstance(state.get("summary_visible"), bool):
            grid.set_summary_visible(state["summary_visible"])
