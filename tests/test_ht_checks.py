from haeppycomplements.haeppytree import HaeppyTree, TreeNode


def sample():
    tree = HaeppyTree(drag_drop=True)
    tree.set_nodes([TreeNode("r", "Raíz", [TreeNode("a", "López", checked=True),
                                          TreeNode("b", "Bruno")])])
    return tree


def test_cascade(qapp):
    t = sample()
    assert t.get_partial_nodes() == [t.get_node("r")]
    t.search("lopez")
    t.set_checked("r",True)
    assert t.get_checked_ids() == ["a","b"]
    t.uncheck_all()
    assert not t.get_checked_nodes()
    t.update_node("a",enabled=False)
    t.check_all()
    assert t.get_checked_ids() == ["b"]
