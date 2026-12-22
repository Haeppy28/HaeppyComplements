import json
import pytest
from haeppycomplements.powergrid import ColumnDef, PowerGrid


def test_json_roundtrip_does_not_include_rows(qapp):
    g = PowerGrid([ColumnDef("a")], [["private data"]])
    g.set_filter("a", "contains", "Bogotá")
    v = g.create_view("Región")
    text = g.view_to_json(v)
    assert "private data" not in text
    assert "Bogotá" in text
    assert g.validate_view(v)
    assert json.loads(text) == g.view_from_json(text) == v


@pytest.mark.parametrize("state", [None, {}, {"version": 8, "columns": []},
    {"version": 7, "columns": [], "filters": {}},
    {"version": 7, "columns": [], "filters": {}, "paging": {"mode": "paged", "page_size": 0,
                                                               "summary_scope": "current"}},
    {"version": 6, "columns": [], "filters": {}},
    {"version": 6, "columns": [], "filters": {}, "headers": {"levels": True, "visible": True}},
    {"version": 6, "columns": [], "filters": {}, "headers": {"levels": 2, "visible": 1}},
    {"version": 3, "columns": [], "filters": {"a": {"checkbox": 0}}},
    {"version": 3, "columns": [], "filters": {"a": {"values": [False]}}},
    {"version": 3, "columns": [], "filters": {"a": {"operator": "oops"}}}])
def test_invalid_state_rejected(qapp, state):
    g = PowerGrid([ColumnDef("a")])
    invalid = dict(id=1, name="Bad", state=state)
    assert not g.validate_view(invalid)
    with pytest.raises(ValueError):
        g.view_from_json(json.dumps(invalid))
    with pytest.raises(ValueError):
        g.set_views([invalid])


def test_v2_with_schema_changes(qapp):
    old = PowerGrid([ColumnDef("old"), ColumnDef("a", width=151)])
    old.sort_by("old", "asc")
    g = PowerGrid([ColumnDef("a"), ColumnDef("new", width=142)])
    g.set_column_width("new", 222)
    g.set_column_visible("new", False)
    g.set_filter("a", "eq", "X")
    g.set_views([dict(id=1, name="old", state=old.save_state())])
    g.apply_view(1)
    assert g.column_width("a") == 151 and g.column_visible("new")
    assert g.column_width("new") == 142
    assert g.sort_state() is None and not g.has_filters()
