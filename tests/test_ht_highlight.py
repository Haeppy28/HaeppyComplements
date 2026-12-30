from haeppycomplements.haeppytree import HaeppyTree, TreeNode
from haeppycomplements.haeppytree import HighlightStyle, SearchMode
from haeppycomplements.haeppytree.search import ranges

def sample():
    tree = HaeppyTree(drag_drop=True)
    tree.set_nodes([TreeNode("r", "Raíz", [TreeNode("a", "López", checked=True),
                                          TreeNode("b", "Bruno")])])
    return tree


def test_utf16_offsets():
    assert list(ranges("🌳 Nómina NOMINA","nomina")) == [(3,6),(10,6)]
    assert list(ranges("Straße","ss")) == [(4,1)]


def test_highlight_pixels(qapp):
    t = sample()
    t.set_highlight_style(HighlightStyle(background="#fc34a1",bold=True,italic=True,underline=True))
    t.search("lopez")
    def colored():
        img = t.view.grab().toImage()
        return any(img.pixelColor(x,y).name()=="#fc34a1"
                   for y in range(0,img.height(),3) for x in range(0,img.width(),3))
    t.resize(450,240)
    t.show()
    qapp.processEvents()
    assert colored()
    t.set_search_mode(SearchMode.FILTER)
    assert not colored()
    t.close()
