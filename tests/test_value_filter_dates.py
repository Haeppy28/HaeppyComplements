from test_summary_calculations import budget
from PySide6.QtCore import Qt


def test_year_month(budget):
    budget.set_filter("day","contains","01/01")
    menu = budget.build_value_filter_menu(4)
    assert menu._collect_selected() == ["01/01/2025"]
    year = menu._tree.topLevelItem(0)
    assert year.checkState(0) == Qt.PartiallyChecked
    menu._search.setText("enero")
    menu.toggle()
    assert len(menu._collect_selected()) == 2
    menu._apply_filter()
    assert budget.summary_raw_value("budget") == 500
