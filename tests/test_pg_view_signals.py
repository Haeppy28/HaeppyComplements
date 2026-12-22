import pytest
from haeppycomplements.powergrid import ColumnDef, PowerGrid


def test_dirty_transitions_and_legacy_state(qapp):
    g = PowerGrid([ColumnDef("a")])
    dirty, legacy = [], []
    g.viewDirtyChanged.connect(dirty.append)
    g.stateChanged.connect(legacy.append)
    g.set_filter("a", "contains", "A")
    g.set_filter("a", "contains", "AB")
    g.clear_filters()
    assert dirty == [True, False] and legacy == []
    g.set_column_width("a", 190)
    assert dirty[-1] is True
    g.reset_view()
    assert dirty[-1] is False


def test_collection_events(qapp):
    g = PowerGrid([ColumnDef("a")])
    events = {}
    for name in ("viewsChanged", "viewApplied", "viewUpdated", "viewRenamed",
                 "viewRemoved", "defaultViewChanged", "viewReset", "viewError"):
        events[name] = []
        getattr(g, name).connect(lambda *args, n=name: events[n].append(args))
    g.set_views([dict(g.create_view("A"), id="abc")])
    g.set_default_view("abc")
    g.apply_default_view()
    g.rename_view("abc", "B")
    saved = g.update_view("abc")
    g.remove_view("abc")
    with pytest.raises(KeyError):
        g.apply_view("missing")
    assert events["viewError"][0][0] == "missing"
    assert events["viewApplied"] == [("abc",)]
    assert events["viewUpdated"] == [(saved,)]
    assert events["viewRenamed"] == [("abc", "B")]
    assert events["defaultViewChanged"] == [("abc",), (None,)]
    assert events["viewRemoved"] == [("abc",)]
    assert events["viewReset"] == [()]
    assert len(events["viewsChanged"]) == 5


def test_filter_notification_observes_applied_view(qapp):
    grid = PowerGrid([ColumnDef("name")], [["A"], ["B"]])
    grid.set_filter("name", "eq", "B")
    grid.set_views([dict(grid.create_view("B"), id=0)])
    grid.reset_view()
    observed = []
    grid.filtersChanged.connect(lambda: observed.append(
        (grid.current_view_id(), grid.has_view_changes(), grid.visible_row_count())))
    grid.apply_view(0)
    assert observed == [(0, False, 1)]
