from haeppycomplements.powergrid import ColumnDef, PowerGrid
import pytest
from openpyxl import load_workbook
from haeppycomplements.powergrid import ExcelExportConfig, ConditionalRule, ConditionalStyle


@pytest.mark.parametrize("mode,value,total", [
    ("typed", -200, "=SUM(B2:B3)"), ("display", "COP -200", "-190,00"), ("raw", "(200.00)", -190)])
def test_export_modes(qapp, tmp_path, mode, value, total):
    cols = [ColumnDef("id"), ColumnDef("n", type="number", summary="sum",
            display_formatter=lambda v: f"COP {v:.0f}")]
    g = PowerGrid(cols, [["=1+1", "(200.00)"], ["B", "10.00"]], summary=True,
                  conditional_rules=[ConditionalRule("neg", "n", "lt", 0, ConditionalStyle("#aa0000"))])
    path = g.export_excel(tmp_path / "out.xlsx", config=ExcelExportConfig(value_mode=mode, open_file=False))
    ws = load_workbook(path).active
    assert ws["A2"].data_type == "s"
    assert ws["B2"].value == value and ws["B4"].value == total
    assert len(ws.conditional_formatting) == int(mode == "typed")
    if mode != "typed":
        assert ws["B2"].font.color.rgb.endswith("AA0000")


def test_menu_and_validation(qapp):
    with pytest.raises(ValueError):
        ExcelExportConfig(value_mode="x")
    g = PowerGrid([ColumnDef("x")])
    menu = g.build_options_menu()
    options = next(a.menu() for a in menu.actions() if a.text() == "Opciones de Excel")
    modes = next(a.menu() for a in options.actions() if a.text() == "Valores de las celdas")
    modes.actions()[2].trigger()
    assert g.get_excel_config().value_mode == "raw"
