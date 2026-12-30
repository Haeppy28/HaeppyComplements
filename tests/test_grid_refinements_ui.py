from test_summary_calculations import budget
from PySide6.QtCore import QSize


def test_remember_size(budget,qtbot):
    menu=budget.build_value_filter_menu(0)
    menu.show_for_header(budget._header,0)
    menu.resize(340,410)
    menu.close()
    second=budget.build_value_filter_menu(4)
    second.show_for_header(budget._header,4)
    assert second.size()==QSize(340,410)
    second.close()


def test_calculation_dialog(budget):
    menu=budget.build_summary_menu("rate")
    menu.actions()[-1].trigger()
    popup=budget._calc_popup
    assert "81,33 %" in popup.result.text()
    popup.fields[1].setCurrentIndex(2)
    popup.fields[3].setCurrentIndex(1)
    popup.apply()
    assert budget.summary_raw_value("rate")==2720
