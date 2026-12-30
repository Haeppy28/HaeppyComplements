from test_htg_lazy_provider import lazy, page, connect
from dataclasses import replace


def test_autoload(lazy,qtbot):
    lazy.set_lazy_config(replace(lazy.get_lazy_config(),auto_load=True,prefetch_threshold=2,block_size=20))
    lazy.loadRequested.connect(lambda r:lazy.provide_data(r.request_id,page(r,60)))
    lazy.resize(470,260)
    lazy.show()
    lazy.load_children("A")
    bar=lazy.view.verticalScrollBar()
    qtbot.waitUntil(lambda:bar.maximum()>0)
    bar.setValue(bar.maximum()-35)
    qtbot.waitUntil(lambda:lazy.loaded_count()>=40,timeout=1500)
