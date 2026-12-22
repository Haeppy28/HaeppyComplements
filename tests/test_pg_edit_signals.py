from haeppycomplements.powergrid import ColumnDef, PowerGrid


def test_signal_payloads(qapp):
    g = PowerGrid([ColumnDef("v", "Valor", type="number", editable=True, minimum=0)],
                  [[1]], track_changes=True)
    signals = ("cellChanged", "rowModified", "changesChanged", "validationFailed",
               "validationCleared", "errorsChanged", "changesAccepted", "changesReverted")
    events = {name: [] for name in signals}
    for name in signals:
        getattr(g, name).connect(lambda *args, n=name: events[n].append(args))
    idx = g.model.index(0, 0)
    assert not g.model.setData(idx, -1)
    assert events["validationFailed"][0][:3] == (0, "v", -1)
    assert not events["cellChanged"]
    assert g.model.setData(idx, 2)
    assert events["validationCleared"] == [(0, "v")]
    assert events["errorsChanged"] == [(1,), (0,)]
    assert events["cellChanged"] == [(0, "v", 1, 2)]
    g.accept_changes()
    assert events["changesAccepted"] == [([0],)]
    assert events["rowModified"] == [(0, True), (0, False)]
    assert events["changesChanged"] == [(1, 1), (0, 0)]
    g.model.setData(idx, 3)
    g.revert_changes()
    assert events["changesReverted"] == [([0],)]
    assert g.current_value(0, "v") == 2
