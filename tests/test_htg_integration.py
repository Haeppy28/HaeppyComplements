from test_htg_api import grid
def test_check_hidden(grid):
    grid.set_checkable(True)
    grid.search("Sur")
    grid.set_checked("a",True)
    assert set(grid.get_checked_ids())=={"101","102"}
    assert grid.aggregation_value("a","amount")==-5
    grid.clear_filters()
    assert grid.aggregation_value("a","amount")==15


def test_sorted_filter_change(grid):
    grid.set_filter("amount","gt","0")
    grid.sort_by("amount","desc")
    grid.update_node("102",data={"amount":30})
    assert [n.id for n in grid.filtered_leaves()]==["102","101","201"]


def test_empty_and_reset(grid,qapp):
    grid.show()
    grid.set_filter("amount","gt","1000")
    grid.resize(720,520)
    qapp.processEvents()
    assert grid._empty.isVisible()
    assert grid._empty.geometry()==grid.view.viewport().rect()
    grid.clear_filters()
    assert not grid._empty.isVisible()


def test_multiple_roots(grid):
    from haeppycomplements.haeppytreegrid import TreeNode
    grid.set_nodes([TreeNode("z","Z",data={"amount":10}),TreeNode("b","B",data={"amount":1})])
    grid.sort_by("amount","asc")
    assert [n.id for n in grid.visible_nodes()]==["b","z"]
    grid.clear()
    assert not grid.filtered_leaves()
