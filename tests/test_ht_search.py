from haeppycomplements.haeppytree import HaeppyTree, TreeNode
from haeppycomplements.haeppytree import SearchMode

def sample():
    tree = HaeppyTree(drag_drop=True)
    tree.set_nodes([TreeNode("r", "Raíz", [TreeNode("a", "López", checked=True),
                                          TreeNode("b", "Bruno")])])
    return tree


def test_modes(qapp):
    t = sample()
    t.select_node("b")
    for mode in SearchMode:
        t.set_search_mode(mode)
        assert t.search("LOPEZ") == [t.get_node("a")]
        assert t.view.isRowHidden(1,t.model.at(t.get_node("r"))) == (mode != SearchMode.HIGHLIGHT)
    assert t.search("b") == [t.get_node("b")]
    assert not t.search("ausente")
    t.clear_search()
    assert t.get_selected_node().id == "b"
