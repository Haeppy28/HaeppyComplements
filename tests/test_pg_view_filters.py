import datetime as dt
import json

import pytest
from haeppycomplements.powergrid import ColumnDef, PowerGrid


def table():
    return PowerGrid([ColumnDef("name"), ColumnDef("date", type="date"),
                      ColumnDef("paid", type="checkbox"), ColumnDef("salary", type="number")],
                     [["Ana", dt.date(2026, 1, 2), False, 30],
                      ["Ana", dt.date(2026, 1, 3), True, 50],
                      ["Luis", dt.date(2026, 1, 2), False, 70]])


def test_combined_filters_round_trip(qapp):
    g = table()
    g.set_filter("salary", "between", "20;60")
    g.set_filter("name", "starts", "A")
    g.set_filter("date", "ge", "01/01/2026")
    g.set_filter("paid", "eq", "false")
    g.proxy.set_value_filter(1, ["02/01/2026"])
    g.proxy.set_value_filter(0, ["Ana", ""])
    g.set_filters_visible(False)
    st = json.loads(json.dumps(g.save_state(include_filters=True)))
    assert st["version"] == 3
    assert st["filters"]["paid"]["checkbox"] is False
    assert st["filters"]["name"]["values"] == ["", "Ana"]
    assert g.visible_rows() == g.rows()[:1]
    b = table()
    b.restore_state(st)
    assert b.save_state(True) == st
    assert b.visible_rows() == g.visible_rows()
    assert not b.filters_visible()


@pytest.mark.parametrize("value", [None, [], ["Ana"], ["Ana", "Luis"]])
def test_empty_selection_different_from_no_filter(qapp, value):
    g = table()
    g.proxy.set_value_filter(0, value)
    st = g.save_state(True)
    g.clear_filters()
    g.restore_state(st)
    assert g.proxy.get_value_filter(0) == (None if value is None else set(value))


def test_v2_preserves_current_filters_and_v3_clears(qapp):
    g = table()
    legacy = g.save_state()
    new = g.save_state(True)
    g.set_filter("name", "eq", "Ana")
    g.restore_state(legacy)
    assert g.visible_row_count() == 2
    g.restore_state(new)
    assert not g.has_filters() and g.filter_of("name") == ("contains", "")
    assert g.visible_row_count() == 3


def test_no_header_editor_and_empty_operator(qapp):
    g = PowerGrid([ColumnDef("a", filter=False), ColumnDef("b")], [["A", 0], ["B", 1]])
    g.set_filter("a", "eq", "A")
    g.set_filter("b", "ne", "")
    st = g.save_state(True)
    g.reset_view()
    g.restore_state(st)
    assert g.filter_of("b") == ("ne", "")
    assert g.visible_row_count() == 1
