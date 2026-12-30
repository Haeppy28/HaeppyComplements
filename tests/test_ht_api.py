from haeppycomplements.haeppytree import HaeppyTree, TreeNode


def sample():
    tree = HaeppyTree(drag_drop=True)
    tree.set_nodes([TreeNode("r", "Raíz", [TreeNode("a", "López", checked=True),
                                          TreeNode("b", "Bruno")])])
    return tree


def test_mutations(qapp):
    t = sample()
    t.add_node(TreeNode("c","C"),"r",1)
    t.update_node("c",text="Centro",data={"code":1})
    assert t.get_children("r")[1].text == "Centro"
    assert t.get_node("c").data["code"] == 1
    assert t.remove_node("c").text == "Centro"
    assert t.get_node("c") is None
    t.clear()
    assert not t.get_nodes()
