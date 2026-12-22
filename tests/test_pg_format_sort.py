from haeppycomplements.powergrid import ColumnDef, PowerGrid
import pytest


@pytest.mark.parametrize("order, ids", [("asc", [1, 3, 2, 4, 0, 5]), ("desc", [2, 4, 3, 1, 0, 5])])
def test_stable_amount_order(qapp, order, ids):
    data = list(enumerate(["", "(200.00)", "10.00", "2.00", "10,00", "bad"]))
    g = PowerGrid([ColumnDef("id"), ColumnDef("n", type="number", preserve_display=True)], data)
    g.sort_by("n", order)
    assert [r[0] for r in g.visible_rows()] == ids


def test_priority(qapp):
    g = PowerGrid([ColumnDef("p", sort_key={"Alta": 1, "Media": 2, "Baja": 3}.get)],
                  [["Baja"], ["Alta"], ["Media"], ["Otras"]])
    g.sort_by("p", "asc")
    assert g.visible_rows() == [["Alta"], ["Media"], ["Baja"], ["Otras"]]


def test_incompatible_keys(qapp):
    g = PowerGrid([ColumnDef("p", sort_key=lambda v: v)], [[1], ["ABC"]])
    errors = []
    g.formattingError.connect(lambda *a: errors.append(a))
    g.sort_by("p", "asc")
    assert errors[0][:3] == (None, "p", "sort_key") and g.visible_row_count() == 2
