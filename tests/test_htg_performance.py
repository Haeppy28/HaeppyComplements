from haeppycomplements.haeppytreegrid import HaeppyTreeGrid,TreeNode,ColumnDef


def test_10000_nodes(qapp):
    grid = HaeppyTreeGrid([ColumnDef("name"),ColumnDef("value",type="number")])
    grid.set_nodes([TreeNode("root","Total",[
        TreeNode(str(i),str(i),data={"value":i}) for i in range(9999)])])
    grid.set_aggregation("value","sum")
    grid.set_filter("value","ge","9990")
    assert len(grid.filtered_leaves())==9
    assert grid.aggregation_value("root","value")==sum(range(9990,9999))
    grid.clear_filters()
    assert len(grid.filtered_leaves())==9999
    grid.deleteLater()
