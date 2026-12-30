from test_htg_api import grid


def test_default_and_menu(grid):
    assert grid.frozen_columns() == ["name"]
    grid.build_column_menu(1).act_freeze.trigger()
    assert grid.frozen_columns() == ["name","code"]
    grid.move_column("amount",1)
    assert grid.visual_order() == grid.column_keys()
    grid.set_column_visible("code",False)
    assert grid.frozen_columns() == ["name"]
    grid.build_column_menu(0).act_unfreeze.trigger()
    assert not grid.frozen_count()
