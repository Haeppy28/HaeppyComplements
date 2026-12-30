from test_htg_lazy_provider import lazy, connect


def test_pending(lazy):
    connect(lazy)
    lazy.load_children("A")
    assert lazy.set_cell_value("A-0","v",20)
    assert not lazy.release_branch("A")
    assert not lazy.reload_branch("A")
    assert lazy.current_value("A-0","v")==20
    lazy.revert_changes()
    assert lazy.release_branch("A")
