from haeppycomplements.haeppytree import HaeppyTree, TreeNode
import pytest

def sample():
    tree = HaeppyTree(drag_drop=True)
    tree.set_nodes([TreeNode("r", "Raíz", [TreeNode("a", "López", checked=True),
                                          TreeNode("b", "Bruno")])])
    return tree


def test_duplicates_and_cycles(qapp):
    t = sample()
    node = TreeNode("x","X")
    with pytest.raises(ValueError):
        t.set_nodes([node,node])
    node.children.append(node)
    with pytest.raises(ValueError):
        t.set_nodes([node])
    assert t.get_parent("a") is t.get_node("r")
    assert [n.id for n in t.get_path("b")] == ["r","b"]
