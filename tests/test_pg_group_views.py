from datetime import date
import json

from haeppycomplements.powergrid import ColumnDef, GroupConfig, GroupLevel, PowerGrid


def table():
    return PowerGrid([ColumnDef("date", type="date"), ColumnDef("region"),
                      ColumnDef("value", type="number")],
                     [[date(2026, 3, 1), "Sur", 12], [date(2026, 3, 1), "Norte", 20]])


def test_version_four_roundtrip(qapp):
    g = table()
    g.set_grouping(GroupConfig(["date", GroupLevel("region", expanded=False, order="desc")],
                               subtotals={"value": "avg"}, subtotal_position="both",
                               show_group_columns=False))
    path = (date(2026, 3, 1), "Sur")
    g.expand_group(path)
    assert g.save_state()["version"] == 2
    view = dict(g.create_view("monthly"), id=1)
    assert view["state"]["version"] == 4
    h = table()
    h.set_views([h.view_from_json(g.view_to_json(view))])
    h.apply_view(1)
    assert h.group_columns() == ["date", "region"]
    assert h.is_group_expanded(path) and h.visible_detail_count() == 1
    assert not h.column_visible("date") and not h.has_view_changes()
    h.collapse_group(path)
    assert h.has_view_changes()
    h.revert_view()
    assert h.is_group_expanded(path)
    h.clear_grouping()
    assert h.column_visible("region") and h.column_visible("date")
    assert h.save_state(True)["version"] == 3


def test_legacy_views_and_new_schema(qapp):
    g = table()
    old = g.create_view("flat")
    g.group_by(["date", "region"])
    grouped = g.create_view("hierarchy")
    g.set_views([dict(old, id=1), dict(grouped, id=2)])
    g.apply_view(1)
    assert not g.is_grouped()
    g.apply_view(2)
    assert g.is_grouped()
    other = PowerGrid([ColumnDef("region")], [["Sur"]])
    other.set_views([dict(grouped, id=1)])
    other.apply_view(1)
    assert other.group_columns() == ["region"]
    grouped["state"]["grouping"]["levels"].append({"column": "region"})
    assert not other.validate_view(grouped)


def test_registered_custom_calculation(qapp):
    def total(rows):
        return sum(r[2] for r in rows)

    g = table()
    g.register_subtotal("total", total)
    g.set_grouping(GroupConfig(["region"], subtotals={"value": total}))
    state = json.loads(json.dumps(g.save_state(True)))
    assert state["grouping"]["subtotals"]["value"] == "custom:total"
    b = table()
    b.register_subtotal("total", total)
    b.restore_state(state)
    assert b.group_subtotal(("Sur",), "value") == 12
