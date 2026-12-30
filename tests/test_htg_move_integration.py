from test_htg_editing import editable


def test_edits_and_views_independent(editable):
    g = editable
    g.set_drag_drop(True)
    g.set_aggregation("share","sum")
    state = g.save_state()
    g.set_cell_value("a","share",25)
    assert g.move_node("a","south")
    g.restore_state(state)
    assert g.aggregation_value("south","share")==75
    assert g.has_moves() and g.has_changes()
    g.revert_moves()
    assert g.current_value("a","share")==25
    assert g.aggregation_value("north","share")==55
    g.revert_changes()
    assert g.current_value("a","share")==20
