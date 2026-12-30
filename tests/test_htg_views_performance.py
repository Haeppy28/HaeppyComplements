from test_htg_api import grid


from haeppycomplements.haeppytreegrid import TreeNode
import json


def test_ten_thousand_nodes(grid):
    grid.set_nodes([TreeNode(str(i),str(i),data={"amount":i}) for i in range(10000)])
    grid.select_node("9999")
    snapshot = json.dumps(grid.save_state())
    assert len(snapshot)<2000
    grid.select_node("1")
    grid.restore_state(json.loads(snapshot))
    assert grid.get_selected_node().id=="9999"
