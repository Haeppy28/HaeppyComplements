from test_htg_lazy_provider import lazy, connect, TreeMemoryConfig
from dataclasses import replace


def test_lru(lazy):
    lazy.set_lazy_config(replace(lazy.get_lazy_config(),memory=TreeMemoryConfig(max_loaded_nodes=2)))
    connect(lazy)
    lazy.load_children("A")
    lazy.collapse_node("A")
    lazy.load_children("B")
    assert lazy.loaded_count()==2 and not lazy.get_children("A")
    assert lazy.memory_info()["estimated_bytes"]>0


def test_pressure_does_not_discard_edit(lazy,qtbot):
    connect(lazy)
    lazy.load_children("A")
    lazy.set_cell_value("A-0","v",90)
    mem=TreeMemoryConfig(max_loaded_nodes=1,protect_expanded=False)
    with qtbot.waitSignal(lazy.memoryLimitReached):
        lazy.set_lazy_config(replace(lazy.get_lazy_config(),memory=mem))
    assert lazy.current_value("A-0","v")==90
