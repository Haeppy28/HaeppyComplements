from test_htg_editing import editable


def test_dirty_signals(editable):
    events=[]
    editable.branchModified.connect(lambda key,value:events.append((key,value)))
    editable.set_cell_value("a","share",26)
    editable.set_cell_value("b","share",28)
    editable.revert_branch("north")
    assert events==[("north",True),("root",True),("north",False),("root",False)]


def test_error_signals(editable):
    events=[]
    editable.errorsChanged.connect(events.append)
    editable.set_cell_value("a","share",-1)
    editable.set_cell_value("a","share",30)
    assert events==[1,0]
