"""save_state / restore_state: round trip and tolerant restore."""
import json
import logging

from haeppycomplements.powergrid import ColumnDef, PowerGrid

from pg_helpers import pump, users_columns, users_grid, users_rows


def _customize(g):
    g.move_column("last", 1)
    g.set_column_visible("profile", False)
    g.set_column_width("name", 222)
    g.sort_by("name", "desc")
    g.set_summary("user", "count")
    g.set_summary("last", "max")
    g.set_filters_visible(False)


def test_state_shape(qapp):
    g = users_grid(qapp, summary=True)
    _customize(g)
    st = g.save_state()
    json.dumps(st)                                  # JSON serializable
    assert st["version"] == 2
    assert [c["key"] for c in st["columns"]] == g.visual_order()
    cols = {c["key"]: c for c in st["columns"]}
    assert cols["profile"]["visible"] is False and cols["name"]["width"] == 222
    assert st["sort"] == {"key": "name", "order": "desc"}
    assert st["summary"] == {"user": "count", "last": "max"}
    assert st["filters_visible"] is False and st["summary_visible"] is True
    g.set_filter("name", "contains", "x")
    assert "x" not in json.dumps(g.save_state()["columns"])   # filters are not saved


def test_round_trip(qapp):
    a = users_grid(qapp, summary=True)
    _customize(a)
    state = json.loads(json.dumps(a.save_state()))
    b = users_grid(qapp, summary=True)
    b.restore_state(state)
    assert b.save_state() == a.save_state()
    assert b.visual_order() == a.visual_order()
    assert b.sort_state() == ("name", "desc")
    assert b.summary_op("last") == "max" and not b.filters_visible()
    assert not b.column_visible("profile") and b.column_width("name") == 222


def test_hidden_column_width_survives(qapp):
    g = users_grid(qapp)
    g.set_column_width("profile", 175)
    g.set_column_visible("profile", False)
    st = {c["key"]: c for c in g.save_state()["columns"]}
    assert st["profile"]["width"] == 175 and st["profile"]["visible"] is False


def test_restore_ignores_unknown_and_appends_missing(qapp):
    g = users_grid(qapp)
    state = {"version": 2, "columns": [
        {"key": "last", "visible": True, "width": 150},
        {"key": "ghost", "visible": False, "width": 10},
        {"key": "user", "visible": True, "width": 90}],
        "sort": {"key": "nope", "order": "asc"}, "summary": {"ghost": "sum", "user": "count"},
        "mystery": 1}
    g.restore_state(state)
    order = g.visual_order()
    assert order[:2] == ["last", "user"] or order.index("last") < order.index("user")
    assert set(order) == {"user", "name", "profile", "state", "last"}
    assert g.column_visible("name") and g.column_visible("state")   # defaults kept
    assert g.sort_state() is None                                   # unknown key ignored
    assert g.summary_op("user") == "count"
    assert g.column_width("last") == 150


def test_missing_column_goes_to_default_position(qapp):
    g = users_grid(qapp)
    state = {"columns": [{"key": k, "visible": True, "width": 100}
                         for k in ("user", "profile", "state", "last")]}
    g.restore_state(state)
    # "name" (default index 1) is inserted at its default position
    assert g.visual_order() == ["user", "name", "profile", "state", "last"]


def test_non_hideable_stays_visible_on_restore(qapp):
    g = users_grid(qapp)
    g.restore_state({"columns": [{"key": "user", "visible": False, "width": 100}]})
    assert g.column_visible("user")


def test_garbage_never_raises(qapp, caplog):
    g = users_grid(qapp, summary=True)
    before = g.save_state()
    caplog.set_level(logging.WARNING, logger="haeppycomplements.powergrid")
    for bad in (None, 5, "x", [], {"columns": "nope"}, {"columns": [1, None, {"key": 3}]},
                {"sort": 7}, {"sort": {"key": "name", "order": "sideways"}},
                {"summary": [1]}, {"summary": {"user": "bogus"}},
                {"columns": [{"key": "name", "visible": "yes", "width": "wide"}]},
                {"filters_visible": "maybe", "summary_visible": 3}):
        g.restore_state(bad)
    assert g.save_state()["columns"][0]["key"] == before["columns"][0]["key"]
    assert any("restore_state" in r.getMessage() for r in caplog.records)


def test_state_changed_signal(qapp):
    g = users_grid(qapp, summary=True)
    seen = []
    g.stateChanged.connect(seen.append)
    g.move_column("last", 0)
    assert seen and seen[-1]["columns"][0]["key"] == "last"
    n = len(seen)
    g.set_column_visible("name", False)
    g.sort_by("user", "asc")
    g.set_summary("user", "count")
    g.set_filters_visible(False)
    g.set_summary_visible(False)
    assert len(seen) == n + 5
    n = len(seen)
    g.set_filter("name", "contains", "x")           # filters do not change the view state
    assert len(seen) == n
    with g.silent_state():
        g.sort_by("user", "desc")
    assert len(seen) == n


def test_width_change_is_debounced(qapp):
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtTest import QTest
    g = users_grid(qapp)
    seen = []
    g.stateChanged.connect(seen.append)
    hdr = g.header
    edge = hdr.sectionViewportPosition(1) + hdr.sectionSize(1) - 1
    QTest.mousePress(hdr.viewport(), Qt.MouseButton.LeftButton, pos=QPoint(edge, 10))
    for dx in (5, 10, 15):
        QTest.mouseMove(hdr.viewport(), QPoint(edge + dx, 10))
        pump(qapp, 2)
    QTest.mouseRelease(hdr.viewport(), Qt.MouseButton.LeftButton, pos=QPoint(edge + 15, 10))
    assert hdr.sectionSize(1) == 165
    assert seen == []                               # debounced 300 ms
    QTest.qWait(450)
    assert len(seen) == 1
    cols = {c["key"]: c for c in seen[0]["columns"]}
    assert cols["name"]["width"] == 165
