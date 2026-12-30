from test_htg_api import grid
from haeppycomplements.haeppytreegrid import HeaderConfig, HeaderGroup, HeaderStyle


def test_group_style(grid):
    grid.set_header_config(HeaderConfig([HeaderGroup("g","Datos",["name","code"])]))
    style = HeaderStyle(background="#eefaff",bold=True)
    grid.set_header_style("g",style)
    grid.set_header_title("g","Centro")
    grid.set_header_level_height(1,40)
    assert grid.get_header_group("g").style == style
    assert grid.get_header_group("g").title == "Centro"
    assert grid._header_bands.height() == 40
