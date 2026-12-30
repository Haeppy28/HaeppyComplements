from test_htg_api import grid


def test_order_and_branch(grid):
    assert not grid.movement_available()
    grid.set_drag_drop(True)
    assert grid.move_down("101")
    assert grid.get_node("a").children[0].id == "102"
    assert grid.move_up("101")
    assert grid.move_node("a","b",0)
    assert grid.get_parent("a").id=="b"
    assert grid.aggregation_value("b","amount")==17
    assert grid.aggregation_value("root","amount")==17
