from test_htg_lazy_provider import lazy, connect


def test_incomplete(lazy):
    connect(lazy)
    for k in ("A","B"):
        lazy.load_children(k)
    assert not lazy.move_node("A-0","B")
    for k in ("A","B"):
        lazy.load_more(k)
        lazy.load_more(k)
    assert lazy.move_node("A-0","B")
    assert not lazy.release_branch("A")
    assert not lazy.release_branch("B")
    lazy.revert_moves()
    assert lazy.release_branch("B")
