from test_htg_lazy_provider import lazy, connect


def test_restore(lazy,qtbot):
    connect(lazy)
    lazy.load_children("A")
    lazy.load_more("A")
    lazy.select_node("A-3")
    state=lazy.save_state()
    lazy.release_branch("A")
    lazy.restore_state(state)
    qtbot.waitUntil(lambda:lazy.loaded_count()==4,timeout=2000)
    assert lazy.get_selected_node().id=="A-3"
