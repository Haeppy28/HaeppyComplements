import pytest

from haeppycomplements.powergrid import ColumnDef, GroupConfig, PowerGrid


def make():
    return PowerGrid([ColumnDef(k) for k in "abcd"], [["A", "X", "P", "Y"]])


@pytest.mark.parametrize("grouped", [False, True])
def test_roundtrip(qapp, grouped):
    g = make()
    original = dict(g.create_view("base"), id=1)
    if grouped:
        g.set_grouping(GroupConfig(["c"]))
    g.move_column("b", 0)
    g.freeze_until("a")
    g.set_filter("b", "contains", "X")
    assert g.save_state()["version"] == 2
    view = dict(g.create_view("frozen"), id=2)
    assert view["state"]["version"] == 5
    h = make()
    h.set_views([original, h.view_from_json(g.view_to_json(view))])
    h.apply_view(2)
    assert h.frozen_columns() == ["b", "a"]
    assert h.is_grouped() == grouped and h.filter_of("b")[1] == "X"
    assert not h.has_view_changes()
    h.unfreeze_columns()
    assert h.has_view_changes()
    h.revert_view()
    assert h.frozen_count() == 2
    h.apply_view(1)
    assert not h.frozen_count() and not h.is_grouped()


def test_invalid_v5(qapp):
    g = make()
    g.set_frozen_count(1)
    view = dict(g.create_view("bad"), id=1)
    for value in (None, True, 0, 4, "1"):
        view["state"]["frozen_count"] = value
        with pytest.raises(ValueError):
            g.set_views([view])
