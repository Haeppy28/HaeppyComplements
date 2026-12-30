from test_htg_api import grid
from haeppycomplements.haeppytreegrid import HeaderConfig, HeaderGroup


def test_split(grid,qapp):
    grid.set_header_config(HeaderConfig([HeaderGroup("g","Datos",["name","code"])]))
    grid.show()
    qapp.processEvents()
    assert len(list(grid._header_bands.fragments())) == 2
    grid.unfreeze_columns()
    assert len(list(grid._header_bands.fragments())) == 1
