from haeppycomplements.powergrid import ColumnDef, PowerGrid, ExcelExportConfig
from openpyxl import load_workbook


def test_batched_progress_and_style_reuse(qapp,tmp_path):
    g = PowerGrid([ColumnDef("n",type="number")],[[i] for i in range(3000)])
    progress = []
    g.exportProgress.connect(lambda done,total: progress.append((done,total)))
    path = g.export_excel(tmp_path/"batch.xlsx",config=ExcelExportConfig(open_file=False))
    ws = load_workbook(path).active
    assert progress[-1] == (3000,3000) and len(progress)<20
    assert len({cell.style_id for cell in ws["A"]}) <= 3


def test_streamed_bands_and_groups(qapp, tmp_path):
    from haeppycomplements.powergrid import HeaderConfig, HeaderGroup, GroupConfig
    g = PowerGrid([ColumnDef("team"), ColumnDef("n", type="number", summary="sum")],
                  [["A", i] for i in range(2000)], summary=True,
                  grouping=GroupConfig(["team"], subtotals={"n":"sum"}),
                  header_config=HeaderConfig([HeaderGroup("band", "Team", ["team","n"])]))
    ws = load_workbook(g.export_excel(tmp_path / "large.xlsx", config=ExcelExportConfig(open_file=False))).active
    assert "A1:B1" in ws.merged_cells and ws.freeze_panes == "A3"
    assert ws["B3"].value == ws["B2004"].value == "=SUM(B4:B2003)"
