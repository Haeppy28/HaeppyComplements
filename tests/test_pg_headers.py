import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QContextMenuEvent
from PySide6.QtTest import QTest

from haeppycomplements.powergrid import ColumnDef, HeaderConfig, HeaderGroup, PowerGrid


def test_optional_and_live(qapp):
    grid = PowerGrid([ColumnDef("x")], [[1]])
    assert grid._header_bands is None and grid.header_levels() == 1
    assert grid.header_path("x") == ()
    changes, levels = [], []
    grid.headerConfigChanged.connect(changes.append)
    grid.headerLevelsChanged.connect(levels.append)
    columns = ["x"]
    config = HeaderConfig([HeaderGroup("a", "A", columns)])
    grid.set_header_config(config)
    columns.clear()
    assert grid.header_path("x") == ("a",)
    grid.set_header_title("a", "Nuevo")
    assert grid.get_header_group("a").title == "Nuevo"
    grid.set_header_level_height(1, 36)
    assert grid._header_bands.height() == 36
    grid.set_header_groups_visible(False)
    assert not grid.header_groups_visible()
    grid.set_header_groups_visible(True)
    grid.clear_header_config()
    assert grid._header_bands.isHidden()
    assert grid.get_header_config() is None and changes[-1] is None
    assert levels == [2, 1, 2, 1]
    assert grid.rows() == [[1]]


def test_events(qapp):
    g = PowerGrid([ColumnDef("x")], header_config=HeaderConfig([HeaderGroup("a", "A", ["x"])]))
    g.show()
    qapp.processEvents()
    clicks, doubles, menus = [], [], []
    g.headerGroupClicked.connect(clicks.append)
    g.headerGroupDoubleClicked.connect(doubles.append)
    g.headerGroupContextRequested.connect(lambda group, pos: menus.append((group, pos)))
    bands = g._header_bands
    point = next(bands.fragments())[1].center()
    QTest.mouseClick(bands, Qt.LeftButton, pos=point)
    QTest.mouseDClick(bands, Qt.LeftButton, pos=point)
    global_pos = bands.mapToGlobal(point)
    qapp.sendEvent(bands, QContextMenuEvent(QContextMenuEvent.Mouse, point, global_pos))
    assert clicks[0].key == doubles[0].key == menus[0][0].key == "a"
    assert menus[0][1] == global_pos
    assert not g.sort_state()
    g.close()


@pytest.mark.parametrize("n", [0, -1, True, 3, "1", None])
def test_bad_level_preserves_state(qapp, n):
    g = PowerGrid([ColumnDef("x")], header_config=HeaderConfig([HeaderGroup("a", "A", ["x"])]))
    with pytest.raises(ValueError):
        g.set_header_levels(n)
    assert g.header_levels() == 2
