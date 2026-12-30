from test_htg_lazy_provider import lazy, connect
from dataclasses import replace


def test_order(lazy,qtbot):
    lazy.set_lazy_config(replace(lazy.get_lazy_config(),remote_sort=True))
    calls=connect(lazy)
    lazy.sort_by("v","desc")
    qtbot.waitUntil(lambda:len(calls)==2)
    assert calls[0].sort==("v","desc")
