from test_htg_lazy_provider import lazy, page, connect, TreeCacheConfig
from dataclasses import replace


def test_cache(lazy,qtbot):
    lazy.set_lazy_config(replace(lazy.get_lazy_config(),cache=TreeCacheConfig(enabled=True,max_blocks=1)))
    calls=connect(lazy)
    lazy.load_children("A")
    lazy.release_branch("A")
    lazy.load_children("A")
    qtbot.waitUntil(lambda:not lazy.is_loading("A"))
    assert len(calls)==1 and lazy.cache_info()["hits"]==1
    lazy.invalidate_branch("A")
    assert lazy.cache_info()["pages"]==0


def test_expiration(lazy,qtbot):
    lazy.set_lazy_config(replace(lazy.get_lazy_config(),cache=TreeCacheConfig(enabled=True,ttl_seconds=.02)))
    calls=connect(lazy)
    lazy.load_children("A")
    lazy.release_branch("A")
    qtbot.wait(40)
    lazy.load_children("A")
    assert len(calls)==2
