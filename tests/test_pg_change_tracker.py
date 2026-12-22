import pytest
from haeppycomplements.powergrid import CellChange, ColumnDef, PowerGrid


def make_grid(track=True):
    return PowerGrid([ColumnDef("id", "ID", is_key=True),
                      ColumnDef("value", "Valor", type="number", editable=True),
                      ColumnDef("name", "Nombre", editable=True)],
                     [{"id": 42, "value": 5, "name": "Ana"},
                      {"id": 17, "value": 3, "name": "Juan"}],
                     editable=True, track_changes=track)


def test_sparse_changes_and_restore(qapp):
    g = make_grid()
    m = g.model
    for v in (6, 9, 12):
        assert m.setData(m.index(0, 1), v)
    assert g.get_changes() == [CellChange(42, "value", 5, 12)]
    assert g.changed_cells() == [(42, "value")]
    assert g.changed_rows() == [g.rows()[0]]
    assert g.current_value(42, "value") == 12
    assert g.original_row(42) == dict(id=42, value=5, name="Ana")
    assert m.setData(m.index(0, 2), "Rosa")
    g.revert_cell(42, "name")
    assert g.rows()[0]["name"] == "Ana"
    assert g.is_row_modified(42)
    assert m.setData(m.index(0, 1), 5)
    assert not g.has_changes()


def test_filtered_sorted_and_partial_accept(qapp):
    g = make_grid()
    g.sort_by("value", "asc")
    assert g.proxy.setData(g.proxy.index(0, 1), 8)
    assert g.is_cell_modified(17, "value")
    g.set_filter("name", "contains", "Ana")
    assert g.visible_row_count() == 1
    assert g.model.setData(g.model.index(0, 1), 7)
    g.accept_row(17)
    assert g.original_value(17, "value") == 8
    g.revert_changes()
    assert [r["value"] for r in g.rows()] == [5, 8]
    assert not g.has_changes()


def test_generated_ids_survive_removal(qapp):
    g = PowerGrid([ColumnDef("a", "A", editable=True)], [["A"], ["B"]], track_changes=True)
    m = g.model
    m.setData(m.index(1, 0), "C")
    g.remove_row(0)
    g.add_row(["D"])
    assert m.row_key(0) == 1 and m.row_key(1) == 2
    assert g.original_value(1, "a") == "B"
    g.revert_row(1)
    assert g.rows() == [["B"], ["D"]]
    m.setData(m.index(0, 0), "C")
    g.remove_row(0)
    assert not g.has_changes()


def test_tracking_requires_unique_keys(qapp):
    g = make_grid()
    with pytest.raises(ValueError):
        g.add_row({"id": 42})
    with pytest.raises(ValueError):
        g.set_rows([{"id": 42}, {"id": 42}])
    assert g.row_count() == 2
    assert not g.model.setData(g.model.index(0, 0), 99)


def test_reset_and_default_opt_out(qapp):
    g = make_grid(False)
    assert g.model.setData(g.model.index(0, 1), 10)
    assert not g.has_changes()
    g = make_grid()
    g.model.setData(g.model.index(0, 1), 7)
    g.model.setData(g.model.index(1, 1), "abc")
    g.set_rows([])
    assert not g.has_errors() and not g.has_changes()
