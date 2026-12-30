from test_htg_api import grid
def test_checklist(grid):
    grid.set_filter("code","starts","1")
    menu = grid.build_value_filter_menu(0)
    assert set(menu._collect_selected())=={"Norte","Sur"}
    menu.valueFilterChanged.emit(0,["Sur"])
    assert [n.id for n in grid.filtered_leaves()]==["102"]
    menu.clearFilterRequested.emit(0)
    assert len(grid.filtered_leaves())==2
