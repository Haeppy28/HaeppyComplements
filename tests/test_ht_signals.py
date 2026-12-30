from haeppycomplements.haeppytree import HaeppyTree, TreeNode


def sample():
    tree = HaeppyTree(drag_drop=True)
    tree.set_nodes([TreeNode("r", "Raíz", [TreeNode("a", "López", checked=True),
                                          TreeNode("b", "Bruno")])])
    return tree


def test_notifications(qapp):
    t = sample()
    batches, changes, searches = [], [], []
    t.checkedNodesChanged.connect(batches.append)
    t.checkStateChanged.connect(lambda node,state:changes.append(node.id))
    t.searchChanged.connect(lambda text,found:searches.append(text))
    t.check_all()
    t.check_all()
    assert batches == [["a","b"]]
    assert set(changes)=={"r","b"}
    t.search("lopez")
    t.clear_search()
    assert searches == ["lopez",""]
