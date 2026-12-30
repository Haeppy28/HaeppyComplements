from test_htg_editing import editable


def test_sort_and_filter(editable):
    g = editable
    g.set_aggregation("share","sum")
    g.sort_by("share","asc")
    g.set_filter("share","lt","40")
    g.set_cell_value("a","share",42)
    assert [n.id for n in g.filtered_leaves()]==["b"]
    assert g.summary_value("share")=="30"
    g.revert_changes()
    assert g.aggregation_value("root","share")==50
    assert [n.id for n in g.filtered_leaves()]==["a","b"]


def test_remove_pending(editable):
    editable.set_cell_value("b","share",7)
    editable.remove_node("b")
    assert not editable.has_changes()


def test_replacing_nodes_clears_journal(editable):
    events=[]
    editable.changesChanged.connect(lambda *args:events.append(args))
    editable.set_cell_value("c","share",40)
    editable.set_nodes([])
    assert events==[(1,1),(0,0)]
    assert not editable.has_changes()


def test_derived_filter_and_summary(editable):
    g = editable
    g.set_calculated_column("total",lambda n:n.data["share"]*2,depends_on=["share"])
    g.set_aggregation("total","sum")
    g.set_filter("total","ge","60")
    assert g.aggregation_value("root","total")==160
    g.set_cell_value("a","share",40)
    assert g.aggregation_value("root","total")==240
    g.revert_cell("a","share")
    assert g.aggregation_value("root","total")==160


def test_hidden_original(editable):
    g = editable
    g.set_cell_value("a","share",25)
    g.search("sur")
    assert g.original_value("a","share")==20
    g.revert_changes()
    assert g.current_value("a","share")==20
