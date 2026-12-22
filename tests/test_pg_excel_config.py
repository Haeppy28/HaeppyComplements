from haeppycomplements.powergrid import ColumnDef, PowerGrid, ExcelExportConfig
import pytest


def test_defaults_and_validation(qapp):
    g = PowerGrid([ColumnDef("x")])
    assert g.get_excel_config().open_file
    for args in (dict(sheet_name="a/b"),dict(scope="other"),dict(block_size=0)):
        with pytest.raises(ValueError):
            ExcelExportConfig(**args)
    with pytest.raises(TypeError):
        g.set_excel_config({})
