from test_htg_lazy_provider import lazy, page, connect
import pytest
from dataclasses import replace


@pytest.mark.parametrize("total",[100000,1000000])
def test_available(lazy,total):
    from time import perf_counter
    start=perf_counter()
    lazy.set_lazy_config(replace(lazy.get_lazy_config(),block_size=100))
    lazy.loadRequested.connect(lambda r:lazy.provide_data(r.request_id,page(r,total)))
    lazy.load_children("A")
    assert lazy.branch_info("A").total==total
    assert lazy.loaded_count()==100 and len(lazy.model.nodes)==102
    print(total,perf_counter()-start,lazy.memory_info())
