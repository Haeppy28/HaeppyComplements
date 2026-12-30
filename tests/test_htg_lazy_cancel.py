from test_htg_lazy_provider import lazy, page, connect
from dataclasses import replace


def test_late_reply(lazy):
    calls=[]
    lazy.loadRequested.connect(calls.append)
    rid=lazy.load_children("A")
    assert lazy.cancel_load("A")
    assert lazy.request_cancelled(rid)
    lazy.provide_data(rid,page(calls[0]))
    assert not lazy.loaded_count()


def test_timeout(lazy,qtbot):
    lazy.set_lazy_config(replace(lazy.get_lazy_config(),request_timeout=.02))
    with qtbot.waitSignal(lazy.loadFailed):
        lazy.load_children("A")
    assert not lazy.is_loading("A")


def test_dispose_with_outstanding_signal_request(qapp):
    from haeppycomplements.haeppytreegrid import HaeppyTreeGrid, ColumnDef, TreeLazyConfig
    from PySide6.QtCore import QEvent, QCoreApplication
    grid=HaeppyTreeGrid([ColumnDef("name")],lazy_config=TreeLazyConfig(enabled=True))
    rid=grid.load_children()
    assert rid
    pending=grid._lazy.active
    grid.deleteLater()
    QCoreApplication.sendPostedEvents(None,QEvent.DeferredDelete)
    assert not pending
