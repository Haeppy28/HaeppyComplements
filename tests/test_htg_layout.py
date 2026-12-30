from test_htg_api import grid


def test_layout_independent(grid):
    grid.move_column("amount",1)
    grid.set_column_width("code",177)
    grid.set_column_visible("code",False)
    grid.set_frozen_count(2)
    layout = grid.save_layout()
    grid.unfreeze_columns()
    grid.reset_columns()
    grid.set_filter("amount","lt","0")
    grid.restore_layout(layout)
    assert grid.save_layout() == layout
    assert grid.filter_of("amount")==("lt","0")
    grid.set_column_visible("code",True)
    assert grid.column_width("code")==177
