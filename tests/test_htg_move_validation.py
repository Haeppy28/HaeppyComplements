from test_htg_api import grid


def test_rejections(grid):
    grid.set_drag_drop(True)
    assert not grid.can_move_node("a","a")
    assert not grid.move_node("root","a")
    assert not grid.move_node("101","b",99)
    grid.set_move_validator(lambda node,dest,pos:False)
    assert not grid.move_node("101","b")
    grid.set_move_validator(None)
    grid.sort_by("amount","asc")
    assert not grid.move_node("101","b")
    grid.sort_by("amount",None)
    grid.set_filter("amount","gt","1")
    assert not grid.can_move_node("101","b")
    grid.clear_filters()
    grid.search("Sur")
    assert not grid.movement_available()
    grid.clear_search()
    assert grid.can_move_node("101","b")
    assert not grid.has_moves()
