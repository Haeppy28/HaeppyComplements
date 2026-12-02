"""Two-tier header: editors under each title, geometry, operator menu, debounce."""
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QComboBox, QLineEdit, QToolButton

from haeppycomplements.powergrid import ColumnDef, PowerGrid
from haeppycomplements.powergrid.ui.header import (
    EDITOR_MARGIN, FILTER_HEIGHT, TITLE_HEIGHT,
)

from pg_helpers import pump, users_grid, values


def _x(g, logical):
    return g.header.sectionViewportPosition(logical) + EDITOR_MARGIN


def test_editors_exist_under_each_title(qapp):
    g = users_grid(qapp)
    for logical in range(5):
        ed = g.header.editor(logical)
        assert ed is not None and ed.objectName() == "PowerGridFilterBox"
        btn = ed.findChild(QToolButton, "PowerGridOperatorButton")
        edit = ed.findChild(QLineEdit, "PowerGridFilterEdit")
        assert btn.width() == 26 and edit.placeholderText() == "Filtrar…"
        assert edit.isClearButtonEnabled()
        assert ed.parent() is g.header.viewport()
        assert ed.y() == TITLE_HEIGHT + EDITOR_MARGIN
        assert ed.x() == _x(g, logical)
        assert ed.width() == g.header.sectionSize(logical) - 2 * EDITOR_MARGIN
    # default operators: text-like contains, datetime ge
    assert g.filter_of("name") == ("contains", "")
    assert g.filter_of("last") == ("ge", "")
    assert g.header.editor(0).op_button.text() == "≈"
    assert g.header.editor(4).op_button.text() == "≥"
    assert g.header.editor(4).op_button.toolTip() == "Es mayor o igual que"


def test_filter_false_has_no_editor(qapp):
    cols = [ColumnDef("a"), ColumnDef("b", filter=False)]
    g = PowerGrid(cols, [{"a": 1, "b": 2}])
    assert g.header.editor(0) is not None and g.header.editor(1) is None


def test_editors_follow_resize_move_hide(qapp):
    g = users_grid(qapp)
    g.header.resizeSection(0, 200)
    pump(qapp)
    for logical in range(5):
        assert g.header.editor(logical).x() == _x(g, logical)
    assert g.header.editor(0).width() == 200 - 2 * EDITOR_MARGIN

    g.move_column("last", 0)
    pump(qapp)
    assert g.visual_order()[0] == "last"
    for logical in range(5):
        assert g.header.editor(logical).x() == _x(g, logical)
    assert g.header.editor(4).x() == EDITOR_MARGIN

    g.set_column_visible("name", False)
    pump(qapp)
    assert g.header.editor(1).isHidden()
    for logical in (0, 2, 3, 4):
        assert not g.header.editor(logical).isHidden()
        assert g.header.editor(logical).x() == _x(g, logical)
    g.set_column_visible("name", True)
    pump(qapp)
    assert not g.header.editor(1).isHidden()


def test_editors_follow_horizontal_scroll(qapp):
    g = users_grid(qapp)
    g.resize(300, 300)
    pump(qapp, 8)
    bar = g.table_view.horizontalScrollBar()
    assert bar.maximum() > 0
    before = g.header.editor(2).x()
    bar.setValue(60)
    pump(qapp)
    assert g.header.editor(2).x() == before - 60
    for logical in range(5):
        assert g.header.editor(logical).x() == _x(g, logical)
    # the options button does not scroll
    btn = g.header.options_button
    assert btn.x() == g.header.viewport().width() - btn.width() - 5


def test_header_height_changes_when_filters_hidden(qapp):
    g = users_grid(qapp)
    assert g.header.height() == TITLE_HEIGHT + FILTER_HEIGHT == 66
    assert g.filters_visible()
    g.set_filters_visible(False)
    pump(qapp)
    assert g.header.header_height() == TITLE_HEIGHT
    assert g.header.height() == TITLE_HEIGHT
    assert g.header.editor(0).isHidden()
    g.set_filters_visible(True)
    pump(qapp)
    assert g.header.height() == 66 and not g.header.editor(0).isHidden()


def test_options_button_geometry(qapp):
    g = users_grid(qapp)
    btn = g.header.options_button
    assert btn.objectName() == "PowerGridOptionsButton"
    assert (btn.width(), btn.height()) == (24, 24)
    assert btn.toolTip() == "Opciones de la tabla"
    assert btn.y() == (TITLE_HEIGHT - 24) // 2
    assert not btn.icon().isNull()


def test_operator_menu_changes_symbol_and_filter(qapp):
    g = users_grid(qapp)
    ed = g.header.editor(1)
    ed.edit.setText("juan")
    g.set_filter("name", "contains", "juan")
    assert len(g.visible_rows()) == 1
    menu = ed.build_operator_menu()
    labels = [a.text() for a in menu.actions() if a.text()]
    assert labels[0] == "≈ Contiene" and labels[-1] == "Varios valores: sepáralos con ;"
    assert not menu.actions()[-1].isEnabled()
    assert menu.operator_actions["contains"].isChecked()
    menu.operator_actions["not_contains"].trigger()     # immediate, no debounce
    assert ed.op_button.text() == "!≈"
    assert ed.op_button.toolTip() == "No contiene"
    assert g.filter_of("name") == ("not_contains", "juan")
    assert len(g.visible_rows()) == 4
    seps = [a for a in menu.actions() if a.isSeparator()]
    assert len(seps) == 5          # 4 groups of the spec + footer separator


def test_operator_button_opens_menu(qapp):
    g = users_grid(qapp)
    ed = g.header.editor(2)
    ed.show_operator_menu()
    pump(qapp)
    assert ed._menu is not None and ed._menu.isVisible()
    ed._menu.close()


def test_typing_is_debounced_and_operator_is_immediate(qapp):
    g = users_grid(qapp, debounce_ms=60)
    ed = g.header.editor(1)
    ed.edit.setText("laura")                 # user typing
    assert len(g.visible_rows()) == 5        # not applied yet
    QTest.qWait(200)
    assert values(g, "user") == ["lrodriguez"]
    assert ed.property("active") is True
    ed.edit.clear()
    QTest.qWait(200)
    assert len(g.visible_rows()) == 5 and ed.property("active") is False


def test_enter_applies_immediately(qapp):
    g = users_grid(qapp, debounce_ms=5000)
    ed = g.header.editor(1)
    ed.edit.setText("ana")
    QTest.keyClick(ed.edit, Qt.Key.Key_Return)
    assert values(g, "user") == ["agarcia"]


def test_set_filter_updates_editor_and_signal(qapp):
    g = users_grid(qapp)
    seen = []
    g.filtersChanged.connect(lambda: seen.append(1))
    g.set_filter("profile", "starts", "analista")
    ed = g.header.editor(2)
    assert ed.text() == "analista" and ed.operator() == "starts" and ed.op_button.text() == "a…"
    assert seen and g.has_filters()
    assert values(g, "user") == ["jperez", "lrodriguez"]
    g.clear_filters()
    assert not g.has_filters() and ed.text() == "" and len(g.visible_rows()) == 5


def test_checkbox_column_uses_combo(qapp):
    cols = [ColumnDef("n", "N"), ColumnDef("c", "Sel", type="checkbox")]
    g = PowerGrid(cols, [{"n": 1, "c": True}, {"n": 2, "c": False}, {"n": 3, "c": True}])
    ed = g.header.editor(1)
    combo = ed.findChild(QComboBox)
    assert [combo.itemText(i) for i in range(3)] == ["Todos", "Marcado", "Desmarcado"]
    assert ed.op_button is None
    combo.setCurrentIndex(1)
    assert [r["n"] for r in g.visible_rows()] == [1, 3]
    combo.setCurrentIndex(2)
    assert [r["n"] for r in g.visible_rows()] == [2]
    g.set_filter("c", "eq", "Todos")
    assert len(g.visible_rows()) == 3 and combo.currentIndex() == 0
    assert g.filter_of("c") == ("eq", "")


def test_header_paints_sort_arrow_in_accent(qapp):
    g = users_grid(qapp)
    g.sort_by("user", "asc")
    pump(qapp)
    img = g.grab().toImage()
    accent = g.tokens()["accent"].lstrip("#")
    ar, ag, ab = (int(accent[i:i + 2], 16) for i in (0, 2, 4))
    hits = 0
    for y in range(4, 28):
        for x in range(0, 120):
            c = img.pixelColor(x, y)
            if abs(c.red() - ar) < 30 and abs(c.green() - ag) < 30 and abs(c.blue() - ab) < 30:
                hits += 1
    assert hits > 5
