from test_htg_api import grid


import json
from haeppycomplements.haeppytreegrid import HeaderConfig, HeaderGroup


def test_full_roundtrip(grid, qtbot):
    grid.set_header_config(HeaderConfig([HeaderGroup("g","Info",["name","code"])]))
    grid.set_header_groups_visible(False)
    grid.set_checked("101",True)
    grid.select_node("102")
    grid.collapse_node("b")
    grid.set_summary_scope("all")
    grid.set_summary_visible(False)
    grid.set_filters_visible(False)
    state = json.loads(json.dumps(grid.save_state()))
    assert grid.validate_state(state)
    grid.reset_state()
    assert not grid.get_checked_ids()
    with qtbot.waitSignal(grid.stateRestored):
        grid.restore_state(state)
    assert grid.save_state() == state


def test_notification(grid, qtbot):
    with qtbot.waitSignal(grid.stateChanged):
        grid.set_column_width("name",300)
