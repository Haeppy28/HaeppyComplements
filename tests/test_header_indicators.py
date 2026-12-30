from test_summary_calculations import budget
from PySide6.QtCore import Qt, QRect
from haeppycomplements.powergrid.ui.header import TITLE_HEIGHT


def test_open_from_header(budget,qtbot):
    budget.resize(930,450)
    budget.show()
    h=budget._header
    col=1
    box=h._menu_rect(QRect(h.sectionViewportPosition(col),0,h.sectionSize(col),TITLE_HEIGHT),col)
    with qtbot.waitSignal(h.contextRequested,timeout=500):
        qtbot.mouseClick(h.viewport(),Qt.LeftButton,pos=box.center())
    menu = getattr(budget,"_options_popup",None) or budget._popup
    menu.close()
    assert menu.actions()[0].text()=="Ordenar ascendente"
    budget.build_value_filter_menu(0).valueFilterChanged.emit(0,["Sur"])
    budget.set_filters_visible(False)
    assert budget._has_value_filter(0)
