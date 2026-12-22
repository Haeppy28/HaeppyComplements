import pytest
from haeppycomplements.powergrid import ColumnDef, GroupConfig, PowerGrid


def table():
    return PowerGrid([ColumnDef("region"), ColumnDef("company"),
                      ColumnDef("amount", type="number", summary="sum")],
                     [["N", "X", 1], ["N", "X", 1], ["N", "Y", 10], ["S", "Z", 5]],
                     grouping=GroupConfig(["region", "company"], subtotals={"amount": "sum"}),
                     summary=True)


@pytest.mark.parametrize("op,expected", [
    ("sum", 12), ("avg", 4), ("distinct", 2), ("count", 3), ("min", 1), ("max", 10)])
def test_aggregate_leaf_rows(qapp, op, expected):
    g = table()
    g.set_subtotal("amount", op)
    assert g.group_subtotal(("N",), "amount") == expected
    g.collapse_all_groups()
    assert g.group_subtotal(("N",), "amount") == expected
    assert g.summary_value("amount") == "17,00"
    g.set_filter("company", "eq", "X")
    assert g.summary_value("amount") == "2,00"
    assert len(g.get_groups()) == 1


def test_custom_result_errors_and_recovery(qapp):
    g = table()
    failures = []
    g.groupCalculationError.connect(lambda *args: failures.append(args))
    g.set_subtotal("amount", lambda rows: 1 / 0)
    assert failures[0][:2] == (("N",), "amount")
    assert g.group_subtotal(("N",), "amount") is None
    g.set_subtotal("amount", lambda rows: sum(r[2] for r in rows) / len(rows))
    assert g.group_subtotal(("N",), "amount") == 4
    g.remove_subtotal("amount")
    assert g.group_subtotals(("N",)) == {}


def test_footer_and_both(qapp):
    g = table()
    for position in ("footer", "both"):
        g.set_subtotal_position(position)
        entries = g.table_view.model().entries
        assert entries[entries.index(("header", ("S",))) - 1] == ("footer", ("N",))
        g.set_subtotals_visible(False)
        assert all(kind != "footer" for kind, _ in g.table_view.model().entries)
        g.set_subtotals_visible(True)
