import pytest

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QLineEdit

from haeppycomplements.powergrid import ColumnDef, ConditionalRule, ConditionalStyle, GroupConfig, PowerGrid


def make(app):
    g = PowerGrid([ColumnDef("id", is_key=True, width=100),
                   ColumnDef("region", editable=True, width=120),
                   ColumnDef("value", type="number", summary="sum", width=260),
                   ColumnDef("other", width=280)],
                  [[i, "A" if i % 2 else "B", i, "text"] for i in range(30)],
                  editable=True, track_changes=True, summary=True, frozen_count=2)
    g.resize(550, 300)
    g.show()
    app.processEvents()
    return g


def test_scroll_summary_keyboard(qapp):
    g = make(qapp)
    left, right = g._frozen_view, g.table_view
    bar = right.horizontalScrollBar()
    bar.setValue(bar.maximum())
    left.verticalScrollBar().setValue(130)
    assert right.verticalScrollBar().value() == 130
    assert left.rowViewportPosition(6) == right.rowViewportPosition(6)
    assert g._summary_bar.cells[0].x() == 0
    assert left.horizontalHeader().sectionViewportPosition(1) == 100
    left.setCurrentIndex(g.proxy.index(6, 1))
    QTest.keyClick(left, Qt.Key_Right)
    assert right.currentIndex().column() == 2
    assert g.header.sectionViewportPosition(2) >= left.width()
    QTest.keyClick(right, Qt.Key_Left)
    assert left.currentIndex().column() == 1
    g.set_filters_visible(False)
    qapp.processEvents()
    assert left.viewport().y() == right.viewport().y()
    g.close()


def test_edit_and_filter(qapp):
    g = make(qapp)
    left = g._frozen_view
    index = left.model().index(0, 1)
    left.setCurrentIndex(index)
    left.edit(index)
    editor = next(e for e in left.viewport().findChildren(QLineEdit) if e.isVisible())
    editor.selectAll()
    QTest.keyClicks(editor, "Test")
    QTest.keyClick(editor, Qt.Key_Return)
    qapp.processEvents()
    assert g.changed_cells() == [(0, "region")]
    g.set_filter("region", "contains", "Test")
    assert left.model().rowCount() == 1
    g.unfreeze_columns()
    assert g.filter_of("region")[1] == "Test"
    g.clear_filters()
    assert g.visible_row_count() == 30
    g.close()


def test_groups(qapp):
    g = make(qapp)
    for _ in range(2):
        g.set_grouping(GroupConfig(["region"], subtotals={"value": "sum"}))
        left = g._frozen_view
        assert left.model() is g.table_view.model()
        assert left.selectionModel() is g.table_view.selectionModel()
        QTest.mouseClick(left.viewport(), Qt.LeftButton, pos=left.visualRect(left.model().index(0, 0)).center())
        qapp.processEvents()
        assert left.model().rowCount() == 17
        assert left.rowViewportPosition(2) == g.table_view.rowViewportPosition(2)
        g.clear_grouping()
        assert left.model() is g.proxy
    g.unfreeze_columns()
    g.set_grouping(GroupConfig(["region"]))
    g.clear_grouping()
    QTest.qWait(20)
    g.set_frozen_count(2)
    assert left.selectionModel() is g.table_view.selectionModel()
    g.close()


def test_filtered_export(qapp, tmp_path):
    excel = pytest.importorskip("openpyxl")
    g = make(qapp)
    g.move_column("region", 0)
    g.set_column_visible("other", False)
    g.set_filter("region", "contains", "A")
    g.sort_by("value", "desc")
    path = tmp_path / "filtered.xlsx"
    g.export_excel(str(path), open_file=False)
    book = excel.load_workbook(path)
    assert book.active.max_column == 3 and book.active.max_row == 16
    assert book.active["A2"].value == "A"
    assert book.active["C2"].value == 29
    book.close()
    g.close()


def test_format_and_theme(qapp):
    g = make(qapp)
    g.set_rules([ConditionalRule("first", "region", "eq", "B",
                                 style=ConditionalStyle(background="#bb2277"))])
    left = g._frozen_view
    for style in ("dark", "light"):
        g.set_style(style)
        qapp.processEvents()
        cell = left.visualRect(left.model().index(0, 1))
        image = left.viewport().grab(cell).toImage()
        assert image.pixelColor(image.width() - 8, 6).name() == "#bb2277"
        assert g.tokens()["scrollbar_handle"] in g.styleSheet()
    g.close()
