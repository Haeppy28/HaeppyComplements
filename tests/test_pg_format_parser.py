from haeppycomplements.powergrid import ColumnDef, PowerGrid
import pytest


@pytest.mark.parametrize("text, expected", [
    ("(1,200.50)", -1200.5), ("1.500", 1500), ("1.500,50", 1500.5),
    ("-0.25", -.25), ("0.00", 0), ("", None), ("N/D", None), (None, None)])
def test_numeric_input(qapp, text, expected):
    g = PowerGrid([ColumnDef("n", type="number", preserve_display=True)], [[text]])
    assert g.display_value(0, "n") == (text or "")
    assert g.interpreted_value(0, "n") == expected


def test_invalid_excluded(qapp):
    col = ColumnDef("n", type="number", value_parser=float, summary="sum", preserve_display=True)
    g = PowerGrid([col], [["1.500"], ["-2.5"], ["bad"], ["inf"], ["nan"], [""]], summary=True)
    assert g.summary_value("n") == "-1,00"
    assert g.interpreted_value(0, "n") == 1.5
    g.set_summary("n", "count")
    assert g.summary_value("n") == "2"
