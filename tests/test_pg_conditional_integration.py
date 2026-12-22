from haeppycomplements.powergrid import ColumnDef, ConditionalRule, ConditionalStyle, PowerGrid


def test_compare_columns_edit_revert_and_visibility(qapp):
    rows = [dict(id="A", goal=8, sales=5), dict(id="B", goal=10, sales=6)]
    rule = ConditionalRule("low", "sales", "lt", compare_column="goal",
                           style=ConditionalStyle(foreground="red"))
    g = PowerGrid([ColumnDef("id", is_key=True), ColumnDef("goal", type="number",
                   editable=True, minimum=0), ColumnDef("sales", type="number")],
                  rows, track_changes=True, editable=True, conditional_rules=[rule])
    g.sort_by("sales", "desc")
    assert g.matching_rows("low") == rows[::-1]
    g.set_filter("id", "eq", "A")
    assert g.matching_rows("low") == rows[:1]
    assert g.matching_rows("low", visible_only=False) == rows
    assert not g.matched_rules("A", "goal")
    assert not g.has_changes()
    assert not g.model.setData(g.model.index(0, 1), -1)
    assert g.matched_rules("A", "sales") == [rule]
    assert g.model.setData(g.model.index(0, 1), 5)
    assert not g.matching_rows("low")
    g.revert_changes()
    assert g.matching_rows("low") == rows[:1]
    g.set_rows([])
    assert not g.matching_rows("low")


def test_custom_row_no_side_effect(qapp):
    def predicate(v, row):
        row["id"] = 9
        return v < row["limit"]

    rule = ConditionalRule("row", "x", "custom", condition=predicate, target="row")
    g = PowerGrid([ColumnDef("id", is_key=True), ColumnDef("limit"), ColumnDef("x")],
                  [[1, 5, 3]], conditional_rules=[rule])
    for column in ("id", "x", "limit"):
        assert g.matched_rules(1, column) == [rule]
    assert g.rows() == [[1, 5, 3]]
