from test_htg_editing import editable


def test_both_axes(editable,qapp):
    editable.resize(240,140)
    editable.show()
    qapp.processEvents()
    view=editable.view
    assert view.verticalScrollBar().width()==10
    assert view.horizontalScrollBar().height()==10
    for bar in (view.verticalScrollBar(),view.horizontalScrollBar()):
        bar.setValue(bar.maximum())
        assert bar.value()>0
