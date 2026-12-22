"""Bound predicate calls independently of host timing."""
from haeppycomplements.powergrid import ColumnDef, ConditionalRule, ConditionalStyle, PowerGrid


def test_only_visible_cells_evaluated_during_paint(qapp):
    calls = []
    grid = PowerGrid([ColumnDef("a"), ColumnDef("b")], [[i, i] for i in range(20000)])
    grid.resize(420, 300)
    grid.add_rule(ConditionalRule("count", "a", "custom", condition=lambda v, row:
                                 calls.append(v) or True, style=ConditionalStyle(bold=True)))
    assert calls == []
    assert grid.matched_rules(0, "b") == [] and not calls
    grid.show()
    qapp.processEvents()
    grid.table_view.viewport().grab()
    assert 0 < len(calls) < 100
    assert max(calls) < 30
    calls.clear()
    assert len(grid.matching_rows("count", visible_only=False)) == 20000
    assert len(calls) == 20000
    grid.close()
