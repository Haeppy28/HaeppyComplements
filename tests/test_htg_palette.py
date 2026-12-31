from haeppycomplements.haeppytreegrid import HaeppyTreeGrid, TreeStyle, ColumnDef


def test_tree_style_is_not_mutated(qtbot):
    style = TreeStyle(accent="#08765d", row_height=40)
    grid = HaeppyTreeGrid([ColumnDef("region"),ColumnDef("name")], style=style,
                          tokens={"accent":"#814829","frozen_divider":"#912938"})
    qtbot.addWidget(grid)
    assert style.accent=="#08765d"
    assert grid.theme.accent=="#814829"
    assert grid.theme.row_height==40
    grid.set_tree_style(TreeStyle(accent="#442288",text="#116622",row_height=42))
    assert grid.theme.row_height==42 and grid.tokens()["text"]=="#116622"
    for h in (grid._header,grid.left):
        assert h._tokens["filter_indicator"]=="#814829"
    assert "#912938" in grid.divider.styleSheet()


def test_tree_recalculates_on_style_change(qtbot):
    grid = HaeppyTreeGrid([ColumnDef("name"),ColumnDef("code")])
    qtbot.addWidget(grid)
    grid.set_tree_style(TreeStyle(accent="#722399",selection="#fff0ee"))
    assert grid.tokens()["filter_check_bg"] == "#722399"
    assert grid.tokens()["selection_bg"]=="#fff0ee"
    grid.set_tree_style(TreeStyle(accent="#ffd522"))
    assert grid.tokens()["accent_text"]=="#000000"
    assert grid.tokens()["selection_bg"]!="#fff0ee"
