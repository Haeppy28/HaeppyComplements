from test_htg_api import grid
from haeppycomplements.haeppytreegrid import SearchMode


def test_modes(grid):
    grid.search("nomina")
    assert [n.id for n in grid.filtered_leaves()]==["201"]
    grid.set_search_mode(SearchMode.HIGHLIGHT)
    assert len(grid.filtered_leaves())==3
    grid.set_filter("amount","lt","0")
    assert len(grid.filtered_leaves())==1
    grid.set_search_mode(SearchMode.FILTER)
    assert not grid.filtered_leaves()
    grid.search("comercial")
    assert [n.id for n in grid.visible_nodes()]==["root","a","102"]


def test_restore_navigation(grid):
    grid.select_node("101")
    grid.search("nomina")
    grid.clear_search()
    assert grid.get_selected_node().id=="101"
