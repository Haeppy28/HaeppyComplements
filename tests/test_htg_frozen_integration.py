from test_htg_api import grid


def test_views(grid,qtbot):
    grid.show()
    qtbot.waitUntil(grid.isVisible)
    left = grid._frozen_view
    assert left.selectionModel() is grid.view.selectionModel()
    left.collapse(grid.model.at(grid.get_node("a")))
    assert not grid.view.isExpanded(grid.model.at(grid.get_node("a")))
    grid.set_filter("amount","lt","0")
    grid.sort_by("amount","desc")
    for n in grid.model.nodes.values():
        idx = grid.model.at(n)
        assert left.isExpanded(idx) == grid.view.isExpanded(idx)
        assert left.isRowHidden(idx.row(),idx.parent()) == (n not in grid._visible)
    grid.left.resizeSection(0,245)
    assert grid.column_width("name") == 245


def test_scroll_and_search(grid,qtbot):
    from haeppycomplements.haeppytreegrid import TreeNode
    grid.set_nodes([TreeNode(str(i),str(i),data={"amount":i}) for i in range(100)])
    grid.resize(420,300)
    grid.set_column_width("amount",450)
    grid.show()
    main, left = grid.view, grid._frozen_view
    qtbot.waitUntil(lambda:main.verticalScrollBar().maximum()>200)
    main.verticalScrollBar().setValue(160)
    assert left.verticalScrollBar().value() == 160
    left.verticalScrollBar().setValue(90)
    assert main.verticalScrollBar().value() == 90
    main.horizontalScrollBar().setValue(100)
    assert left.horizontalScrollBar().value() == 0
    grid.search("missing")
    assert grid._empty.isVisible()
    grid.search("")
    assert not grid._empty.isVisible()
