from test_htg_lazy_provider import lazy, page, connect
from dataclasses import replace


def test_queue(lazy):
    lazy.set_lazy_config(replace(lazy.get_lazy_config(),max_concurrent_requests=1))
    calls=[]
    lazy.loadRequested.connect(calls.append)
    first=lazy.load_children("A")
    assert not lazy.load_more("A")
    second=lazy.load_children("B")
    assert len(calls)==1 and len(lazy.loading_branches())==2
    lazy.provide_data(first,page(calls[0]))
    assert calls[1].request_id==second
    lazy.provide_data(second,page(calls[1]))
    assert lazy.loaded_count()==4
