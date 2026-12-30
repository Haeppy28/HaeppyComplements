from test_htg_editing import editable


def test_journal(editable):
    g = editable
    for value in (25,40,35):
        assert g.set_cell_value("a","share",value)
    change, = g.get_changes()
    assert (change.row_key,change.column,change.original_value,change.current_value)==("a","share",20,35)
    g.set_cell_value("a","share",20)
    assert not g.has_changes()


def test_revert_levels(editable):
    g = editable
    for key in "abc":
        g.set_cell_value(key,"amount",4)
        g.set_cell_value(key,"share",10)
    g.revert_cell("a","amount")
    assert g.is_node_modified("a") and not g.is_cell_modified("a","amount")
    g.revert_node("a")
    assert len(g.get_changes())==4
    g.revert_branch("north")
    assert g.changed_nodes()==[g.get_node("c")]
    g.revert_changes()
    assert g.summary_value("share")=="100"


def test_new_baseline(editable):
    g = editable
    g.set_cell_value("a","share",25)
    assert g.accept_changes()
    assert not g.has_changes()
    g.set_cell_value("a","share",35)
    g.revert_changes()
    assert g.current_value("a","share")==25
