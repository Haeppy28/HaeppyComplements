from test_htg_editing import editable


import pytest


def test_chain(editable):
    g = editable
    g.set_calculated_column("total",lambda n:n.data["amount"]*2,depends_on=["amount"])
    g.set_calculated_column("amount",lambda n:n.data["share"]*100,depends_on=["share"])
    assert g.current_value("a","total")==4000
    assert not g.set_cell_value("a","amount",0)
    g.set_cell_value("a","share",25)
    assert g.current_value("a","total")==5000 and len(g.get_changes())==1
    g.revert_node("a")
    assert g.current_value("a","total")==4000


def test_cycle(editable):
    g = editable
    g.set_calculated_column("amount",lambda n:5,depends_on=["share"])
    with pytest.raises(ValueError):
        g.set_calculated_column("share",lambda n:0,depends_on=["amount"])
    assert g.set_cell_value("a","share",12)
    assert g.current_value("a","amount")==5


def test_error(editable):
    g = editable
    failures=[]
    g.calculationError.connect(lambda n,k,msg:failures.append(n.id))
    g.set_calculated_column("total",lambda n:100/n.data["share"],depends_on=["share"])
    g.set_cell_value("c","share",0)
    assert failures==["c"] and not g.accept_changes()
    g.revert_changes()
    assert g.current_value("c","total")==2
    assert g.validate_all()


def test_only_dependent_formulas_run(editable):
    seen=[]
    g = editable
    g.set_calculated_column("total",lambda n:seen.append(n.id) or 2*n.data["share"],depends_on=["share"])
    seen.clear()
    g.set_cell_value("a","amount",2)
    assert not seen
    g.set_cell_value("b","share",10)
    assert seen==["b"]
