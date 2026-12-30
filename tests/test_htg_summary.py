from test_htg_api import grid
from haeppycomplements.haeppytreegrid import SummaryScope


def test_scopes(grid):
    grid.set_filter("amount","lt","0")
    assert grid.summary_value("amount")=="-5"
    assert grid.aggregation_value("root","amount")==-5
    grid.set_summary_scope(SummaryScope.ALL)
    assert grid.summary_value("amount")=="17"
    assert grid.aggregation_value("root","amount")==17
    assert len(grid.filtered_leaves())==1
    grid.set_summary_scope("filtered")
    grid.set_summary("name","count")
    assert grid.summary_value("name")=="1 de 3"


def test_pick_operation(grid):
    menu=grid.build_summary_menu("amount")
    menu.summary_actions["max"].trigger()
    assert grid.summary_value("amount")=="20"


def test_summary_menu_starts_with_operation(grid):
    assert grid.build_summary_menu("amount").actions()[0].text() == "Ninguno"
