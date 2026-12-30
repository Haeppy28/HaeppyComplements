from test_htg_lazy_provider import lazy, connect


def test_frozen(lazy,qtbot):
    connect(lazy)
    lazy.show()
    idx=lazy.model.at(lazy.get_node("A"))
    lazy._frozen_view.expand(idx)
    assert lazy.view.isExpanded(idx)
    assert lazy.model.rowCount(idx)==2
    assert lazy.model.at(lazy.get_node("A-0")).parent()==idx
