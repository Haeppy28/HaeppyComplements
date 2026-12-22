"""Large grouped data sets should not recompute totals when folding groups."""
from time import perf_counter

from haeppycomplements.powergrid import ColumnDef, GroupConfig, PowerGrid


def test_20000_rows(qapp):
    calls = []

    def total(rows):
        calls.append(len(rows))
        return sum(row[2] for row in rows)

    g = PowerGrid([ColumnDef("area"), ColumnDef("team"), ColumnDef("value", type="number")],
                  [[i % 10, i % 100, i] for i in range(20000)])
    start = perf_counter()
    g.set_grouping(GroupConfig(["area", "team"], subtotals={"value": total}))
    assert perf_counter() - start < 2
    assert len(calls) == 110 and sum(calls) == 40000
    assert g.visible_detail_count() == 20000
    assert g.table_view.model().rowCount() == 20110
    g.collapse_all_groups()
    assert g.visible_row_count() == 20000 and g.table_view.model().rowCount() == 10
    g.expand_all_groups()
    assert len(calls) == 110 and g.visible_detail_count() == 20000
    assert sum(info.subtotals["value"] for info in g.get_groups()) == sum(range(20000))
