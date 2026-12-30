from test_htg_lazy_provider import lazy, page, connect


def test_external(lazy):
    def receive(r):
        result=page(r)
        result.aggregates={"v":100}
        result.metadata={"totals":{"v":500}}
        lazy.provide_data(r.request_id,result)
    lazy.loadRequested.connect(receive)
    lazy.load_children("A")
    lazy.set_summary_scope("provider")
    assert lazy.aggregation_value("A","v")==100
    assert lazy.summary_value("v")=="500"
    lazy.set_summary_scope("all")
    assert lazy.summary_value("v")=="3"
