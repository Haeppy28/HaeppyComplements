from haeppycomplements.powergrid import ColumnDef, PowerGrid, ExcelExportConfig
from openpyxl import load_workbook
from haeppycomplements.powergrid import ConditionalRule, ConditionalStyle


def test_native_and_custom(qapp,tmp_path):
    g = PowerGrid([ColumnDef("v",type="number"), ColumnDef("name")], [[-1,"x"],[2,"y"]],
        conditional_rules=[
            ConditionalRule("neg","v","lt",0,ConditionalStyle("#bb1234")),
            ConditionalRule("custom","name","custom",style=ConditionalStyle(background="#ffaabb"),
                            condition=lambda value,row: row["v"] == -1)])
    ws = load_workbook(g.export_excel(tmp_path/"rules.xlsx",config=ExcelExportConfig(open_file=False))).active
    assert ws.conditional_formatting["A2:A3"][0].operator == "lessThan"
    assert ws["B2"].fill.fgColor.rgb.endswith("FFAABB")
    assert not ws["B3"].fill.fgColor.rgb.endswith("FFAABB")
