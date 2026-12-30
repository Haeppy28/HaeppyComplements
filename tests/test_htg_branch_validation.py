from test_htg_editing import editable


def test_branch(editable):
    g = editable
    g.set_branch_validator(lambda branch,leaves: branch.id!="north" or sum(n.data["share"] for n in leaves)==50)
    g.set_cell_value("b","share",20)
    assert g.get_errors()[0].row_key=="north"
    g.search("Sur")
    assert not g.validate_all()
    g.revert_branch("north")
    assert g.validate_all()


def test_global(editable):
    g = editable
    g.set_global_validator(lambda leaves: sum(n.data["share"] for n in leaves)==100)
    g.set_cell_value("a","share",25)
    g.collapse_all()
    g.set_filter("share","gt","45")
    assert not g.accept_changes()
    assert g.has_changes()
    g.set_cell_value("b","share",25)
    assert g.accept_changes()
