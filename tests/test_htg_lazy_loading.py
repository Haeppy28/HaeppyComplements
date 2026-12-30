from test_htg_lazy_provider import page, lazy, connect, TreeLoadState, TreeLoadResult


def test_expansion(lazy):
    calls=connect(lazy)
    resets=[]
    lazy.model.modelReset.connect(lambda:resets.append(True))
    lazy.expand_node("A")
    assert len(calls)==1 and lazy.loaded_count()==2
    assert lazy.branch_info("A").state==TreeLoadState.PARTIAL
    lazy.release_branch("A")
    assert not lazy.loaded_count() and not resets


def test_unknown_total(lazy):
    lazy.loadRequested.connect(lambda r:lazy.provide_data(r.request_id,TreeLoadResult([],has_more=False)))
    lazy.load_children("B")
    assert not lazy.has_more("B")


def test_duplicate_response_preserves_rows(lazy):
    calls=[]
    lazy.loadRequested.connect(calls.append)
    rid=lazy.load_children("A")
    lazy.provide_data(rid,page(calls[0]))
    rid=lazy.load_more("A")
    lazy.provide_data(rid,page(calls[0]))
    assert lazy.branch_info("A").state==TreeLoadState.ERROR
    assert lazy.loaded_count()==2
