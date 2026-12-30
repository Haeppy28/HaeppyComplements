from test_htg_lazy_provider import lazy, connect


def test_offsets(lazy):
    calls=connect(lazy)
    for _ in range(4):
        lazy.load_more("A")
    assert [r.offset for r in calls]==[0,2,4]
    assert lazy.loaded_count()==5 and not lazy.has_more("A")
    assert lazy.aggregation_value("A","v")==15
    assert lazy.summary_value("v")=="15"
