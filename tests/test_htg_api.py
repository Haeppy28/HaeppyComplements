import pytest
from haeppycomplements.haeppytreegrid import HaeppyTreeGrid, TreeNode, ColumnDef


@pytest.fixture
def grid(qapp):
    cols = [ColumnDef("name","Nombre",width=220),ColumnDef("code","Código"),
            ColumnDef("amount","Saldo",type="number",format="#,##0",summary="sum")]
    def leaf(name,code,amount):
        return TreeNode(code,name,data={"code":code,"amount":amount})
    nodes = [TreeNode("root","Empresa",[
        TreeNode("a","Comercial",[leaf("Norte","101",20),leaf("Sur","102",-5)],expanded=True),
        TreeNode("b","Soporte",[leaf("Nómina","201",2)],expanded=True)],expanded=True)]
    widget = HaeppyTreeGrid(cols,nodes=nodes)
    widget.set_aggregation("amount","sum")
    widget.resize(660,420)
    yield widget
    widget.close()
    widget.deleteLater()


def test_mutations(grid):
    grid.add_node(TreeNode("c","Caja",data={"amount":3}),"b")
    assert grid.aggregation_value("root","amount") == 20
    grid.update_node("c",data={"amount":6})
    assert grid.summary_value("amount") == "23"
    grid.remove_node("c")
    assert grid.get_node("c") is None
    grid.clear()
    assert not grid.visible_nodes()


def test_invariants(qapp):
    with pytest.raises(ValueError):
        HaeppyTreeGrid([])
    with pytest.raises(ValueError):
        HaeppyTreeGrid([ColumnDef("n"),ColumnDef("n")])


def test_invalid_data_does_not_replace_tree(grid):
    with pytest.raises(TypeError):
        grid.set_nodes([TreeNode("bad","Bad",data=123)])
    assert grid.summary_value("amount")=="17"


def test_numeric_source_with_custom_display(qapp):
    grid = HaeppyTreeGrid([ColumnDef("label"),ColumnDef("price",type="number",
        display_formatter=lambda n:f"{n:.2f}")])
    grid.set_nodes([TreeNode("n","A",data={"price":-100.5})])
    idx = grid.model.at(grid.get_node("n")).siblingAtColumn(1)
    assert idx.data()=="-100.50"
    grid.set_filter("price","lt","0")
    assert grid.filtered_leaves()[0].id=="n"
