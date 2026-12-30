from test_htg_api import grid
def test_layout(grid):
    grid.set_column_visible("name",False)
    grid.move_column("amount",0)
    assert grid.visual_order()==["name","amount","code"]
    assert grid.column_visible("name")
    grid.set_column_width("amount",180)
    assert grid.column_width("amount")==180
    grid.set_column_visible("code",False)
    assert not grid.column_visible("code")
    grid.reset_columns()
    assert grid.column_visible("code")
    assert grid.visual_order()==grid.column_keys()
