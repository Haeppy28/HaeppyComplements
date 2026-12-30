from test_htg_api import grid
def test_order_is_local(grid):
    grid.select_node("101")
    grid.sort_by("amount","asc")
    assert [n.id for n in grid.visible_nodes()]==["root","b","201","a","102","101"]
    assert grid.get_selected_node().id=="101"
    assert grid.get_children("a")[0].id=="101"
    grid.sort_by("amount",None)
    assert [n.id for n in grid.filtered_leaves()]==["101","102","201"]
