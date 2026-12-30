from ..haeppytree.state import validate as validate_tree
from ..powergrid.core.filters import OPERATOR_CODES, normalize_operator
from .aggregation import check_operation


def require(condition, field):
    if not condition:
        raise ValueError(f"Estado inválido en {field}")


def strings(items):
    return isinstance(items, list) and all(isinstance(x, str) for x in items)


def validate_layout(layout):
    require(isinstance(layout, dict), "layout")
    for key in ("columns", "hidden"):
        items = layout.get(key)
        require(strings(items) and len(set(items)) == len(items), key)
    require(strings(layout.get("stretch", [])), "stretch")
    widths = layout.get("widths")
    require(isinstance(widths, dict) and all(isinstance(k, str) and type(v) is int
            and 0 < v <= 1048575 for k, v in widths.items()), "widths")
    require(type(layout.get("frozen")) is int and layout["frozen"] >= 0, "frozen")


def validate(grid, s):
    require(isinstance(s, dict) and type(s.get("version")) is int, "version")
    if s["version"] == 1:
        validate_tree(s)
        return
    require(s["version"] == 2, "version")
    validate_tree(dict(s, version=1))
    from ..powergrid.core.summary_types import decode_calculations
    decode_calculations(s.get("summary_calculations", {}))
    validate_layout(s)
    loaded = s.get("loaded",{})
    require(isinstance(loaded,dict) and all(isinstance(k,str) and type(v) is int and v>=0
            for k,v in loaded.items()),"loaded")
    for key in ("filters_visible", "summary", "groups_visible"):
        require(type(s.get(key)) is bool, key)
    require(type(s.get("levels")) is int and s["levels"] >= 1, "levels")
    require(isinstance(s.get("search"), str), "search")
    require(s.get("scope") in ("filtered","all","provider"), "scope")
    order = s.get("sort")
    require(order is None or (strings(order) and len(order)==2 and order[1] in ("asc","desc")), "sort")
    for field in ("filters", "values", "operations"):
        require(isinstance(s.get(field), dict) and all(isinstance(k,str) for k in s[field]), field)
    for key, pair in s["filters"].items():
        require(strings(pair) and len(pair)==2 and normalize_operator(pair[0]) in OPERATOR_CODES, key)
    for key, values in s["values"].items():
        require(strings(values), key)
    for key, op in s["operations"].items():
        if key in grid._index:
            check_operation(grid.column_def(key), op)
