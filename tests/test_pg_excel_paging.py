from haeppycomplements.powergrid import ColumnDef, PowerGrid, ExcelExportConfig
from openpyxl import load_workbook
from haeppycomplements.powergrid import PagingConfig


def test_export_independent_scope(qapp,tmp_path):
    g = PowerGrid([ColumnDef("x",type="number")],[[i] for i in range(8)],
                  paging=PagingConfig(mode="paged",page_size=2,summary_scope="filtered"))
    g.set_filter("x","ge","3")
    g.sort_by("x","desc")
    g.next_page()
    for scope, values in [("current",[5,4]),("filtered",[7,6,5,4,3])]:
        config = ExcelExportConfig(scope=scope,open_file=False)
        ws = load_workbook(g.export_excel(tmp_path/"a.xlsx",config=config)).active
        assert [c.value for c in ws["A"][1:]] == values
        assert g.current_page() == 2 and g.get_paging().summary_scope == "filtered"


def test_loaded_rows(qapp, tmp_path):
    g = PowerGrid([ColumnDef("x", type="number")], [[i] for i in range(7)],
                  paging=PagingConfig(mode="load_more", page_size=2))
    g.load_more()
    config = ExcelExportConfig(scope="loaded", open_file=False)
    ws = load_workbook(g.export_excel(tmp_path / "loaded.xlsx", config=config)).active
    assert [cell.value for cell in ws["A"][1:]] == [0, 1, 2, 3]
