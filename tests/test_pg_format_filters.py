from haeppycomplements.powergrid import ColumnDef, PowerGrid
def test_filter_operands_use_parser(qapp):
    g = PowerGrid([ColumnDef("x", type="number", value_parser=float, preserve_display=True)],
                  [["1.500"], ["2.00"], ["3.00"]])
    g.set_filter("x", "eq", "1.500")
    assert g.visible_rows() == [["1.500"]]
    g.set_filter("x", "between", "1.500;2.00")
    assert g.visible_rows() == [["1.500"], ["2.00"]]
    g.set_filter("x", "contains", ".50")
    assert g.visible_rows() == [["1.500"]]


def test_value_menu_uses_display(qapp):
    g = PowerGrid([ColumnDef("x", type="number", preserve_display=True)],
                  [["2.00"], ["10.00"], ["(9.00)"], ["2,00"]])
    assert g._value_filter_values(0) == ["(9.00)", "2.00", "2,00", "10.00"]
    g.proxy.set_value_filter(0, ["2,00"])
    assert g.visible_rows() == [["2,00"]]
