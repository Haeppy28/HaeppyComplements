from haeppycomplements.haeppytree import HaeppyTree, TreeNode
import json
import pytest

def sample():
    tree = HaeppyTree(drag_drop=True)
    tree.set_nodes([TreeNode("r", "Raíz", [TreeNode("a", "López", checked=True),
                                          TreeNode("b", "Bruno")])])
    return tree


def test_state_roundtrip(qapp):
    t = sample()
    t.select_node("b")
    state = json.loads(json.dumps(t.save_state()))
    t.search("lopez")
    assert t.save_state() == state
    t.clear_search()
    t.uncheck_all()
    t.collapse_all()
    t.restore_state(state)
    assert t.save_state() == state
    with pytest.raises(ValueError):
        t.restore_state({"version":8})
    t.remove_node("b")
    t.restore_state(state)
    assert t.get_selected_node() is None
