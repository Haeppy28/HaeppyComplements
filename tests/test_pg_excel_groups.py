from haeppycomplements.powergrid import ColumnDef, PowerGrid, ExcelExportConfig
from openpyxl import load_workbook
from haeppycomplements.powergrid import GroupConfig


def test_nested_aggregates(qapp,tmp_path):
    g = PowerGrid([ColumnDef("r"),ColumnDef("e"),ColumnDef("v",type="number",summary="sum")],
                  [["N","A",2],["S","A",5],["S","B",7]],summary=True,
                  grouping=GroupConfig(["r","e"],subtotals={"v":"sum"}))
    def save():
        return load_workbook(g.export_excel(tmp_path/"groups.xlsx", config=ExcelExportConfig(open_file=False))).active
    ws = save()
    assert ws["C5"].value == "=SUM(C7:C7,C9:C9)"
    assert ws["C10"].value == "=SUM(C4:C4,C7:C7,C9:C9)"
    g.collapse_group(("N",))
    ws = save()
    assert ws["A3"].value == "S" and ws["A4"].value == "A"
    assert ws["C2"].value == 2 and ws["C8"].value == 14


def test_group_order_from_unfiltered_rows(qapp, tmp_path):
    g = PowerGrid([ColumnDef("r"), ColumnDef("v", type="number")],
                  [["A", 0], ["B", 1], ["A", 2]], grouping=GroupConfig(["r"]))
    g.set_filter("v", "ge", "1")
    ws = load_workbook(g.export_excel(tmp_path / "order.xlsx", config=ExcelExportConfig(open_file=False))).active
    assert [ws["A2"].value, ws["A4"].value] == [node.value for node in g.get_groups()] == ["A", "B"]
