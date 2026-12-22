import pytest

from haeppycomplements.powergrid import ColumnDef, PowerGrid


def table():
    g = PowerGrid([ColumnDef("a"), ColumnDef("b")], [["N", 1], ["S", 2]])
    first = g.create_view("General")
    first["id"] = 0
    g.set_filter("a", "eq", "N")
    north = g.create_view("Norte", default=True)
    north["id"] = "n"
    g.set_views([first, north])
    return g


def test_collection_is_detached_and_names_are_unique(qapp):
    g = table()
    assert g.current_view() is None
    draft = g.create_view("  Otra ")
    assert draft["name"] == "Otra" and draft["id"] is None
    assert len(g.get_views()) == 2
    views = g.get_views()
    views[0]["state"]["columns"].clear()
    assert len(g.get_view(0)["state"]["columns"]) == 2
    with pytest.raises(ValueError):
        g.create_view(" NORTE ")
    with pytest.raises(ValueError):
        g.rename_view(0, "norte")
    assert g.rename_view("n", "Regional")["name"] == "Regional"


@pytest.mark.parametrize("change", [{"id": 0}, {"id": None}, {"id": True},
                                     {"name": " general "}, {"name": "  "}])
def test_atomic_load(qapp, change):
    g = table()
    g.apply_default_view()
    old = g.get_views()
    with pytest.raises(ValueError):
        g.set_views([old[0], dict(old[1], **change)])
    assert g.get_views() == old
    assert g.current_view_id() == "n"


def test_apply_update_default_and_remove(qapp):
    g = table()
    g.apply_default_view()
    assert g.current_view()["id"] == "n"
    assert g.visible_rows() == [["N", 1]]
    g.set_filter("a", "eq", "S")
    assert g.has_view_changes()
    g.revert_view()
    assert not g.has_view_changes() and g.visible_row_count() == 1
    g.set_filter("a", "eq", "S")
    saved = g.update_view("n")
    assert not g.has_view_changes()
    assert saved["state"]["filters"]["a"]["text"] == "S"
    g.set_default_view(0)
    assert not g.get_view("n")["default"]
    g.apply_default_view()
    assert g.current_view_id() == 0 and g.visible_row_count() == 2
    g.apply_view("n")
    assert g.visible_rows() == [["S", 2]]
    g.remove_view("n")
    assert g.current_view_id() is None
    assert g.visible_row_count() == g.row_count() == 2
    g.remove_view(0)
    g.apply_default_view()
    assert not g.get_views()


def test_multiple_defaults_rejected(qapp):
    g = table()
    with pytest.raises(ValueError):
        g.set_views([dict(v, default=True) for v in g.get_views()])
    assert g.get_view(0)["default"] is False
