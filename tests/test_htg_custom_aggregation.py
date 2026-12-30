from test_htg_editing import editable


def test_filtered(editable):
    g = editable
    g.set_aggregation("share",lambda leaves:sum(sorted(n.data["share"] for n in leaves)[-2:]))
    assert g.aggregation_value("root","share")==80
    g.set_filter("share","lt","50")
    assert g.aggregation_value("root","share")==50
    g.set_summary_scope("all")
    assert g.aggregation_value("root","share")==80 and g.summary_value("share")=="100"


def test_bad_callback(editable):
    errors=[]
    editable.aggregationError.connect(lambda n,k,msg:errors.append(n.id))
    editable.set_aggregation("share",lambda leaves:1/0)
    assert set(errors)=={"root","north","south"}
