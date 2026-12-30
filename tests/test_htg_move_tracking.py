from test_htg_api import grid


from haeppycomplements.haeppytreegrid import NodeMove


def test_history(grid):
    grid.set_drag_drop(True)
    assert grid.move_node("101","b",1)
    assert grid.get_moves()==[NodeMove("101","a",0,"b",1)]
    assert grid.move_up("101")
    assert grid.undo_move()
    assert grid.is_node_moved("101")
    assert grid.move_node("102","b",0)
    assert grid.revert_moves()
    assert [n.id for n in grid.get_node("a").children]==["101","102"]
    assert not grid.has_moves()
    grid.move_down("101")
    grid.accept_moves()
    assert not grid.undo_move()
