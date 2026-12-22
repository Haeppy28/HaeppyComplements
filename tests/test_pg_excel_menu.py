from haeppycomplements.powergrid import ColumnDef, PowerGrid, ExcelExportConfig
from haeppycomplements.powergrid import PagingConfig


def test_options(qapp):
    g = PowerGrid([ColumnDef("x")],[[1]],summary=True,paging=PagingConfig(mode="paged"))
    menu = g.build_options_menu()
    sub = next(a.menu() for a in menu.actions() if a.text()=="Opciones de Excel")
    assert sub.actions()[0].isChecked()
    sub.actions()[1].trigger()
    assert g.get_excel_config().scope == "filtered"
    assert g.get_paging().summary_scope == "current"
    sub.actions()[-1].trigger()
    assert not g.get_excel_config().include_summary
