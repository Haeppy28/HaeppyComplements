import pytest
from haeppycomplements.powergrid import ColumnDef, GroupConfig, HeaderConfig, HeaderGroup, PowerGrid


def make(title):
    config = HeaderConfig([HeaderGroup("top", title, children=[HeaderGroup("sub", "Sub", ["a", "b"])])])
    return PowerGrid([ColumnDef(k) for k in "abcd"], [["A", "B", "C", "D"]], header_config=config)


@pytest.mark.parametrize("frozen, grouped", [(0, False), (1, False), (0, True), (1, True)])
def test_v6_roundtrip(qapp, frozen, grouped):
    g = make("OldTitle")
    g.set_header_levels(2)
    g.set_header_groups_visible(False)
    g.set_frozen_count(frozen)
    if grouped:
        g.set_grouping(GroupConfig(["c"]))
    g.set_filter("a", "contains", "A")
    assert g.save_state()["version"] == 2
    v = dict(g.create_view("test"), id=1)
    assert v["state"]["version"] == 6
    text = g.view_to_json(v)
    assert "OldTitle" not in text
    h = make("NewTitle")
    h.set_views([h.view_from_json(text)])
    h.apply_view(1)
    assert h.get_header_group("top").title == "NewTitle"
    assert not h.header_groups_visible() and h.get_header_config().levels == 2
    assert h.frozen_count() == frozen and h.is_grouped() == grouped
    assert h.filter_of("a")[1] == "A" and not h.has_view_changes()
    h.set_header_groups_visible(True)
    assert h.has_view_changes() and h.header_levels() == 2
    h.revert_view()
    assert not h.header_groups_visible()


def test_legacy_and_missing_groups(qapp):
    g = make("NewTitle")
    old = PowerGrid([ColumnDef(k) for k in "abcd"])
    old.restore_state(g.save_state(True))
    assert old.header_levels() == 1
    g.set_views([dict(old.create_view("legacy"), id=2)])
    g.set_header_levels(1)
    g.apply_view(2)
    assert g.header_levels() == 3
    old.set_header_config(HeaderConfig([HeaderGroup("only", "Only", ["a"])]))
    old.restore_state(g.save_state(True))
    assert old.header_levels() == 2
