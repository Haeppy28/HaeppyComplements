"""Building a PowerGrid must never show any of its pieces as a separate window."""
from PySide6.QtCore import QCoreApplication, QEvent, QObject
from PySide6.QtWidgets import QApplication, QWidget

from haeppycomplements.powergrid import ColumnDef, PowerGrid

from pg_helpers import pump, users_columns, users_rows


class _WindowShowSpy(QObject):
    """Records every top-level widget that receives a Show event."""

    def __init__(self):
        super().__init__()
        self.windows = []

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.Show and isinstance(obj, QWidget) and obj.isWindow():
            self.windows.append(type(obj).__name__)
        return False


def _windows_shown_while(qapp, build):
    spy = _WindowShowSpy()
    qapp.installEventFilter(spy)
    try:
        widget = build()
        pump(qapp)
    finally:
        qapp.removeEventFilter(spy)
    return widget, spy.windows


def test_building_a_grid_with_summary_shows_no_window(qapp):
    parent = QWidget()
    grid, shown = _windows_shown_while(
        qapp, lambda: PowerGrid(users_columns(), users_rows(), parent, summary=True))
    assert shown == []
    assert grid.summary_visible()


def test_summary_bar_belongs_to_the_grid(qapp):
    grid = PowerGrid(users_columns(), users_rows(), summary=True)
    assert grid._summary_bar.parent() is not None
    assert not grid._summary_bar.isWindow()
    parent = QWidget()
    parent.resize(800, 400)
    grid.setParent(parent)
    parent.show()
    pump(qapp)
    assert grid._summary_bar.isVisible()


def test_destroy_before_initial_summary_layout(qapp):
    grid = PowerGrid(users_columns(), users_rows(), summary=True)
    grid.deleteLater()
    QCoreApplication.sendPostedEvents(grid, QEvent.Type.DeferredDelete)
    qapp.processEvents()


def test_destroy_before_sorted_edit_refresh(qapp):
    grid = PowerGrid([ColumnDef("name", editable=True)], [["Ana"], ["Luis"]], editable=True)
    grid.sort_by("name", "asc")
    assert grid.model.setData(grid.model.index(0, 0), "Zoe")
    grid.deleteLater()
    QCoreApplication.sendPostedEvents(grid, QEvent.Type.DeferredDelete)
    qapp.processEvents()
