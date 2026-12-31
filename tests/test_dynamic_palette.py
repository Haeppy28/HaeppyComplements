from PySide6.QtCore import Qt
from test_summary_calculations import budget
from test_pg_filter_palette import contains
from haeppycomplements.powergrid import ColumnDef, PowerGrid


def test_live_popup(budget):
    menu = budget.build_value_filter_menu(0)
    menu.show_for_header(budget._header,0)
    menu._list.item(0).setCheckState(Qt.Unchecked)
    menu._search.setText("Sur")
    before = menu._collect_selected()
    budget.set_tokens({"accent":"#773fc1","muted":"#245311"})
    assert menu.isVisible()
    assert menu._search.text()=="Sur" and menu._collect_selected()==before
    assert contains(menu.items.itemDelegate().checks[1],"#773fc1")
    assert "#773fc1" in menu.styleSheet()
    assert "#245311" in menu.count.styleSheet()
    menu.close()


def test_calculation_and_menu(budget):
    menu = budget.build_summary_menu("rate")
    menu.actions()[-1].trigger()
    dialog = budget._calc_popup
    dialog.fields[1].setCurrentIndex(2)
    column = budget.build_column_menu(0)
    budget.set_tokens({"accent":"#08765d","menu_icon":"#ae452a"})
    assert dialog.fields[1].currentIndex()==2
    assert "#08765d" in dialog.result.styleSheet()
    assert contains(column.act_asc.icon(),"#ae452a")
    dialog.close()


def test_two_palettes(qtbot):
    grids = [PowerGrid([ColumnDef("x")], [["a"]], tokens={"accent":color})
             for color in ("#08765d","#773fc1")]
    for grid in grids:
        qtbot.addWidget(grid)
    a,b = [g.build_value_filter_menu(0) for g in grids]
    grids[0].set_tokens({"accent":"#ae452a"})
    assert contains(a.master.icon(),"#ae452a")
    assert contains(b.master.icon(),"#773fc1")
