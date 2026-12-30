from haeppycomplements.haeppytree import HaeppyTree, TreeNode
from haeppycomplements.haeppytree import TreeStyle

def sample():
    tree = HaeppyTree(drag_drop=True)
    tree.set_nodes([TreeNode("r", "Raíz", [TreeNode("a", "López", checked=True),
                                          TreeNode("b", "Bruno")])])
    return tree


def test_styles(qapp):
    t = sample()
    t.set_tree_style(TreeStyle(indent=31,row_height=40))
    assert t.view.indentation() == 31
    t.set_search_visible(False)
    assert t.input.isHidden()
