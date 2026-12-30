from test_htg_lazy_provider import lazy, connect
from dataclasses import replace


def test_query(lazy,qtbot):
    lazy.set_lazy_config(replace(lazy.get_lazy_config(),remote_filters=True))
    calls=connect(lazy)
    lazy.set_filter("v","gt","1")
    qtbot.waitUntil(lambda:len(calls)==2)
    assert calls[0].filters["v"]["operator"]=="gt"
