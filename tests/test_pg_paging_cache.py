from haeppycomplements.powergrid import ColumnDef, PowerGrid, PagingConfig, PageCacheConfig, PageResult


def test_lru_and_refresh(qapp):
    g = PowerGrid([ColumnDef("x")], paging=PagingConfig(mode="paged", source="external", page_size=1,
                  cache=PageCacheConfig(enabled=True, max_pages=2)))
    calls = []

    def reply(req):
        calls.append(req.page)
        g.set_page_result(PageResult(req.request_id, [[req.page]], 4))

    g.pageRequested.connect(reply)
    for i in (1, 2, 1, 3, 2):
        g.go_to_page(i)
    assert calls == [1, 2, 3, 2]
    assert g.cache_info()["hits"] == 1 and g.cache_info()["pages"] == 2
    g.reload_page()
    assert len(calls) == 5
    g.sort_by("x", "desc")
    assert g.cache_info()["pages"] == 1
    g.clear_page_cache()
    assert not g.cache_info()["pages"]


def test_expire(monkeypatch):
    from haeppycomplements.powergrid.core import paging_cache
    clock = [10]
    monkeypatch.setattr(paging_cache, "monotonic", lambda: clock[0])
    cache = paging_cache.PageCache(PageCacheConfig(enabled=True, ttl_seconds=2))
    cache.put((1,), "value")
    clock[0] += 2
    assert cache.get((1,)) is None


def test_switch_provider_and_filter_namespace(qapp):
    from dataclasses import replace
    cfg = PagingConfig(mode="paged", source="external", context="one", page_size=1,
                       cache=PageCacheConfig(enabled=True, invalidate_on_filter=False))
    grid = PowerGrid([ColumnDef("x")], paging=cfg)
    calls = []

    def fetch(req):
        calls.append(req)
        value = req.filters[0].text if req.filters else req.context
        grid.set_page_result(PageResult(req.request_id, [[value]], 1))

    grid.pageRequested.connect(fetch)
    grid.first_page()
    grid.set_filter("x", "eq", "A")
    assert grid.rows() == [["A"]]
    grid.clear_filters()
    assert grid.rows() == [["one"]] and len(calls) == 2
    grid.set_paging(replace(cfg, context="two"))
    assert grid.rows() == [["two"]] and len(calls) == 3
    assert grid.cache_info()["pages"] == 1
    grid.invalidate_page(1)
    grid.first_page()
    assert len(calls) == 4
