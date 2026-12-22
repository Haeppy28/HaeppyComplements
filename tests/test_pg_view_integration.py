from haeppycomplements.powergrid import ColumnDef, ConditionalRule, PowerGrid


def test_preserve_edits_errors_and_rules(qapp):
    rule = ConditionalRule("large", "v", "gt", 10)
    g = PowerGrid([ColumnDef("id", is_key=True),
                   ColumnDef("v", type="number", editable=True, minimum=0, summary="sum")],
                  [["A", 9], ["B", 1]], conditional_rules=[rule],
                  track_changes=True, editable=True, summary=True)
    g.set_filter("id", "eq", "B")
    g.set_views([dict(g.create_view("B"), id=1)])
    g.reset_view()
    g.model.setData(g.model.index(0, 1), 12)
    g.model.setData(g.model.index(1, 1), -1)
    g.apply_view(1)
    assert g.visible_rows() == [["B", 1]]
    assert g.has_errors() and g.is_cell_modified("A", "v")
    assert g.matched_rules("A", "v") == [rule]
    assert not g.has_view_changes()
    g.reset_view()
    assert g.original_value("A", "v") == 9 and g.current_value("A", "v") == 12
    assert g.has_errors()


def test_view_layout_and_summary_are_restored(qapp):
    grid = PowerGrid([ColumnDef("id"), ColumnDef("name"), ColumnDef("amount", type="number")],
                     [[1, "Ana", 50], [2, "Luis", 30]], summary=True)
    grid.set_column_width("name", 174)
    grid.set_column_visible("id", False)
    grid.move_column("amount", 0)
    grid.set_summary("amount", "sum")
    grid.set_filter("name", "eq", "Ana")
    grid.set_views([dict(grid.create_view("Ana"), id=1)])
    grid.reset_view()
    assert grid.summary_op("amount") is None and grid.column_visible("id")
    grid.apply_view(1)
    assert grid.visual_order() == ["amount", "id", "name"]
    assert grid.column_width("name") == 174 and not grid.column_visible("id")
    assert grid.summary_value("amount") == "50,00"
    assert not grid.has_view_changes()
    grid.set_summary_visible(False)
    assert grid.has_view_changes()
    grid.revert_view()
    assert grid.summary_visible() and not grid.has_view_changes()
