from test_htg_api import grid
def test_intersection_and_restore(grid):
    grid.select_node("201")
    grid.collapse_node("a")
    grid.set_filter("amount","lt","0")
    assert [n.id for n in grid.visible_nodes()]==["root","a","102"]
    grid.set_filter("code","starts","2")
    assert not grid.filtered_leaves()
    grid.clear_column_filter("code")
    assert grid.filter_of("amount")==("lt","0")
    assert len(grid.filtered_leaves())==1
    grid.clear_filters()
    assert grid.get_selected_node().id=="201"
    assert not grid.get_node("a").expanded


def test_zero(grid):
    grid.set_filter("amount","gt",0)
    assert len(grid.filtered_leaves())==2
