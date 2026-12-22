from haeppycomplements.powergrid import ColumnDef, PowerGrid


def test_reuse_model_and_selection(qapp):
    g = PowerGrid([ColumnDef(k) for k in "abcd"], [[i, "A", "B", "C"] for i in range(10000)])
    resets = []
    g.proxy.modelReset.connect(lambda: resets.append(1))
    g.set_frozen_count(1)
    pane = g._frozen_view
    for count in [2, 1, 0, 3] * 10:
        g.set_frozen_count(count)
        assert g._frozen_view is pane
        assert pane.model() is g.proxy
        assert pane.selectionModel() is g.table_view.selectionModel()
    assert not resets
