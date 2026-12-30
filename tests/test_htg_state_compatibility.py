from test_htg_api import grid


def test_tree_v1_and_stale_ids(grid):
    warnings = []
    grid.stateRestoreWarning.connect(warnings.append)
    grid.restore_state(dict(version=1,checked=["102"],expanded=["root","removed"],selected="a"))
    assert grid.get_checked_ids() == ["102"]
    assert grid.get_selected_node().id == "a"
    assert "removed" in warnings[0]
    state = grid.save_state()
    state["columns"].append("deleted")
    grid.restore_state(state)
    assert "deleted" in warnings[-1]
