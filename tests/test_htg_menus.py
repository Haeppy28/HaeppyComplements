from test_htg_api import grid
def test_options(grid):
    menu = grid.build_options_menu()
    actions = {a.text():a for a in menu.actions()}
    actions["Mostrar casillas"].trigger()
    assert grid.checks
    actions["Ocultar resumen"].trigger()
    assert not grid.summary_visible()
    actions["Total general"].trigger()
    assert grid.summary_scope().value=="all"
    calls=[]
    grid.reloadRequested.connect(lambda:calls.append(1))
    actions["Recargar datos"].trigger()
    assert calls==[1]


def test_columns(grid):
    menu = grid.build_column_menu(2)
    menu.act_asc.trigger()
    assert grid.sort_state()==("amount","asc")
    panel = grid.show_columns_panel()
    assert not panel.checkboxes["name"].isEnabled()
    panel.checkboxes["code"].click()
    panel.close()
    assert not grid.column_visible("code")
