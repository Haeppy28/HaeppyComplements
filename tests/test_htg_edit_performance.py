from haeppycomplements.haeppytreegrid import HaeppyTreeGrid,TreeNode,ColumnDef


def test_edit_in_ten_thousand_nodes(qapp):
    g = HaeppyTreeGrid([ColumnDef("name"),ColumnDef("amount",type="number",editable=True),
                        ColumnDef("total",type="number")],editable=True,track_changes=True)
    g.set_calculated_column("total",lambda n:2*n.data["amount"],depends_on=["amount"])
    g.set_aggregation("total","sum")
    g.set_nodes([TreeNode("r","Root",[TreeNode(str(i),str(i),data={"amount":1}) for i in range(9999)])])
    assert g.set_cell_value("8000","amount",5)
    assert g.aggregation_value("r","total")==20006
    g.revert_changes()
    assert g.aggregation_value("r","total")==19998
    g.deleteLater()
