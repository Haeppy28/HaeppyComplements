from test_htg_lazy_provider import lazy, page, connect
from dataclasses import replace


def test_failed_block(lazy):
    calls=[]
    lazy.loadRequested.connect(calls.append)
    rid=lazy.load_children("A")
    lazy.provide_data(rid,page(calls[0]))
    rid=lazy.load_more("A")
    lazy.provide_error(rid,"offline")
    assert lazy.loaded_count()==2 and lazy.branch_info("A").error=="offline"
    lazy.set_lazy_config(replace(lazy.get_lazy_config(),block_size=3))
    rid=lazy.retry_load("A")
    assert (calls[-1].offset,calls[-1].limit)==(2,2)
    lazy.provide_data(rid,page(calls[-1]))
    assert lazy.loaded_count()==4
