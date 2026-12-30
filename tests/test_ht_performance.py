from haeppycomplements.haeppytree import HaeppyTree, TreeNode



def test_ten_thousand(qapp):
    t = HaeppyTree()
    t.set_nodes([TreeNode("root","Equipo",[TreeNode(str(i),f"Persona {i}") for i in range(9999)])])
    assert len(t.search("Persona 9998")) == 1
    t.clear_search()
    t.check_all()
    assert t.get_node("root").marked == 9999
