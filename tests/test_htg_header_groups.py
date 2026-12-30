from test_htg_api import grid
from haeppycomplements.haeppytreegrid import HeaderConfig, HeaderGroup


def test_levels(grid):
    grid.set_header_config(HeaderConfig([HeaderGroup("g","Datos",["name","code"])]))
    assert grid.header_path("name") == ("g",)
    assert grid.header_levels() == 2
    grid.set_header_groups_visible(False)
    assert grid.header_levels() == 1
    grid.set_header_levels(2)
    grid.clear_header_config()
    assert not grid.header_groups_visible()
