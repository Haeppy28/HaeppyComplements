from haeppycomplements.powergrid import ColumnDef, PowerGrid
from PySide6.QtCore import Qt


def test_raw_journal_and_parsed_validation(qapp):
    col = ColumnDef("x", type="number", editable=True, preserve_display=True, minimum=-100,
                    validator=lambda v, row: "too high" if v > row["limit"] else None)
    g = PowerGrid([ColumnDef("limit", type="number", preserve_display=True), col],
                  [["10.00", "(2.00)"]], editable=True, track_changes=True)
    m = g.model
    ix = m.index(0, 1)
    assert ix.data(Qt.EditRole) == "(2.00)"
    assert not m.setData(ix, "(101.00)") and not m.setData(ix, "20.00")
    assert not m.setData(ix, "oops")
    assert m.setData(ix, "5.00") and g.validate_all()
    assert g.current_value(0, "x") == "5.00" and g.sort_value(0, "x") == 5
    g.revert_changes()
    assert g.display_value(0, "x") == "(2.00)" and g.sort_value(0, "x") == -2


def test_parser_run_once_on_edit(qapp):
    called = []
    g = PowerGrid([ColumnDef("n", type="number", editable=True,
                  value_parser=lambda v: called.append(v) or float(v))], [["1"]], editable=True)
    assert g.model.setData(g.model.index(0, 0), "1.500")
    assert called == ["1", "1.500"]
    assert g.interpreted_value(0, "n") == 1.5
