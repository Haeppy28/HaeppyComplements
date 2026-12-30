import pytest
from test_htg_api import grid
from haeppycomplements.haeppytreegrid import TreeExcelExportConfig as Config


@pytest.mark.parametrize("bad",[{"scope":"all"},{"sheet_name":"Bad/Name"},{"block_size":0},
                                {"path_headers":"Title"},{"value_mode":"bad"},{"include_path":1}])
def test_invalid(bad):
    with pytest.raises((TypeError,ValueError)):
        Config(**bad)


def test_config(grid):
    config = Config(scope="leaves",path_headers=["Empresa"])
    grid.set_excel_config(config)
    assert grid.get_excel_config().path_headers==("Empresa",)
    assert grid.build_column_menu(0).act_export.isVisible()
