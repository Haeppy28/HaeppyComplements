from haeppycomplements.powergrid import ColumnDef, PowerGrid, ExcelExportConfig
from openpyxl import load_workbook
from haeppycomplements.powergrid import HeaderConfig, HeaderGroup


def test_split_frozen_band(qapp,tmp_path):
    g = PowerGrid([ColumnDef(k) for k in "abcd"],[[1,2,3,4]],frozen_count=2,
                  header_config=HeaderConfig([HeaderGroup("one","Equipo",list("abcd"))]))
    ws = load_workbook(g.export_excel(tmp_path/"headers.xlsx", config=ExcelExportConfig(open_file=False))).active
    assert set(map(str,ws.merged_cells.ranges)) == {"A1:B1","C1:D1"}
    assert ws.freeze_panes == "C3"
    assert ws["A1"].value == ws["C1"].value == "Equipo"
