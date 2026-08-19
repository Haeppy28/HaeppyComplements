"""Tests del estado de icono selected_checked (hover + marcada) del menu."""
from PySide6.QtCore import Qt, QEvent

from haeppycomplements.powergrid.ui.filter_menu import (
    HeaderContextMenu, MENU_ICON_STATES,
)


def _px(img, pred):
    return sum(1 for y in range(img.height()) for x in range(img.width())
               if pred(img.pixelColor(x, y)))


def _icon_px(menu, key, pred):
    return _px(getattr(menu, f"_act_{key}").icon().pixmap(32, 32).toImage(), pred)


def _is_red(c):   return c.red() > 180 and c.green() < 90 and c.blue() < 90
def _is_green(c): return c.green() > 120 and c.red() < 90 and c.blue() < 90
def _is_dark(c):  return c.red() < 80 and c.green() < 80 and c.blue() < 80


def test_state_in_constants():
    assert "selected_checked" in MENU_ICON_STATES


def test_hover_checked_uses_selected_checked(qapp):
    m = HeaderContextMenu(0, "Codigo", ["A"], current_sort=(0, Qt.SortOrder.AscendingOrder))
    assert m._act_asc.isChecked()
    m.action_icons("asc", selected=("sort_up.svg", "#00ff00"),
                   selected_checked=("check.svg", "#ff0000"))
    m._on_action_hovered(m._act_asc)
    assert _icon_px(m, "asc", _is_red) > 100


def test_fallback_to_selected(qapp):
    m2 = HeaderContextMenu(0, "Codigo", ["A"], current_sort=(0, Qt.SortOrder.AscendingOrder))
    m2.action_icons("asc", selected=("sort_up.svg", "#00ff00"))
    m2._on_action_hovered(m2._act_asc)
    assert _icon_px(m2, "asc", _is_green) > 100


def test_hover_unchecked_uses_selected(qapp):
    m3 = HeaderContextMenu(0, "Codigo", ["A"])
    m3.action_icons("asc", selected=("sort_up.svg", "#00ff00"))
    assert not m3._act_asc.isChecked()
    m3._on_action_hovered(m3._act_asc)
    assert _icon_px(m3, "asc", _is_green) > 100


def test_restore_when_moving_away(qapp):
    m4 = HeaderContextMenu(0, "Codigo", ["A"], current_sort=(0, Qt.SortOrder.AscendingOrder))
    m4.action_icons("asc", selected_checked=("check.svg", "#ff0000"))
    m4.action_icons("copy", selected=("clipboard.svg", "#00ff00"))
    m4._on_action_hovered(m4._act_asc)
    assert _icon_px(m4, "asc", _is_red) > 100
    m4._on_action_hovered(m4._act_copy)
    assert _icon_px(m4, "asc", _is_dark) > 100  # base checked (negro)
    assert _icon_px(m4, "copy", _is_green) > 100


def test_apply_icons_keeps_hover(qapp):
    m5 = HeaderContextMenu(0, "Codigo", ["A"], current_sort=(0, Qt.SortOrder.AscendingOrder))
    m5.action_icons("asc", selected_checked=("check.svg", "#ff0000"))
    m5._on_action_hovered(m5._act_asc)
    m5._apply_icons()
    assert _icon_px(m5, "asc", _is_red) > 100


def test_leave_event_restores_base(qapp):
    m5 = HeaderContextMenu(0, "Codigo", ["A"], current_sort=(0, Qt.SortOrder.AscendingOrder))
    m5.action_icons("asc", selected_checked=("check.svg", "#ff0000"))
    m5._on_action_hovered(m5._act_asc)
    m5.leaveEvent(QEvent(QEvent.Type.Leave))
    assert _icon_px(m5, "asc", _is_dark) > 100


def test_state_validation(qapp):
    m6 = HeaderContextMenu(0, "Codigo", ["A"])
    m6.action_icons("asc", selected_checked="check.svg")  # no debe lanzar
    try:
        m6.action_icons("asc", inventado="x")
        raise AssertionError("deberia lanzar ValueError")
    except ValueError:
        pass


def test_no_selected_no_hover_change(qapp):
    m7 = HeaderContextMenu(0, "Codigo", ["A"], current_sort=(0, Qt.SortOrder.AscendingOrder))
    before = m7._act_asc.icon().pixmap(32, 32).toImage()
    m7._on_action_hovered(m7._act_asc)
    after = m7._act_asc.icon().pixmap(32, 32).toImage()
    assert before == after
