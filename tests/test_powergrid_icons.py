"""Tests de la API de iconos parametrizables del menu del encabezado."""
import os
import tempfile

from PySide6.QtCore import Qt, QPoint

from haeppycomplements.powergrid import setup_table
from haeppycomplements.powergrid.core.column_def import ColumnDef
from haeppycomplements.powergrid.ui.filter_menu import (
    HeaderContextMenu, MENU_ACTION_KEYS, MENU_ICON_STATES,
    MENU_ICON_DEFAULTS, _normalize_spec,
)

TMP = tempfile.gettempdir()


def _px(img, pred):
    return sum(1 for y in range(img.height()) for x in range(img.width())
               if pred(img.pixelColor(x, y)))


def _icon_px(menu, key, pred):
    return _px(getattr(menu, f"_act_{key}").icon().pixmap(32, 32).toImage(), pred)


def _is_red(c):    return c.red() > 180 and c.green() < 90 and c.blue() < 90
def _is_white(c):  return c.red() > 220 and c.green() > 220 and c.blue() > 220
def _is_green(c):  return c.green() > 120 and c.red() < 90 and c.blue() < 90
def _is_gray(c):   return abs(c.red() - 107) < 40 and abs(c.green() - 114) < 40 and abs(c.blue() - 128) < 40
def _is_blue(c):   return c.blue() > 180 and c.red() < 90 and c.green() < 90
def _is_magenta(c): return c.red() > 180 and c.green() < 90 and c.blue() > 180
def _is_orange(c): return c.red() > 200 and 100 < c.green() < 190 and c.blue() < 80


def test_normalize_spec():
    assert _normalize_spec("sort_up.svg") == ("sort_up.svg", None)
    assert _normalize_spec(("clipboard.svg", "#ff0000")) == ("clipboard.svg", "#ff0000")
    assert _normalize_spec(None) is None
    assert _normalize_spec(["a.svg", "#fff"]) == ("a.svg", "#fff")
    try:
        _normalize_spec(42)
        raise AssertionError("deberia lanzar TypeError")
    except TypeError:
        pass


def test_defaults_and_non_null(qapp):
    assert MENU_ICON_DEFAULTS["asc"] == {"normal": "sort_up.svg", "checked": "sort_up_active.svg"}
    assert MENU_ICON_DEFAULTS["export"]["normal"] == "excel.svg"
    assert MENU_ACTION_KEYS == ("asc", "desc", "clear", "copy", "filters", "export")
    assert MENU_ICON_STATES == ("normal", "checked", "selected", "selected_checked", "disabled")
    m = HeaderContextMenu(0, "Codigo", ["A"], current_sort=(0, Qt.SortOrder.AscendingOrder),
                          filter_row_visible=True)
    assert m._act_asc.isChecked() and m._act_filters.isChecked()
    for key in MENU_ACTION_KEYS:
        assert not getattr(m, f"_act_{key}").icon().isNull(), key


def test_override_normal_tint(qapp):
    m = HeaderContextMenu(0, "Codigo", ["A"])
    m.action_icons("copy", normal=("clipboard.svg", "#ff0000"))
    assert _icon_px(m, "copy", _is_red) > 100


def test_checked_override(qapp):
    m = HeaderContextMenu(0, "Codigo", ["A"], current_sort=(0, Qt.SortOrder.AscendingOrder))
    m.action_icons("asc", checked="check_white.svg")
    assert _icon_px(m, "asc", _is_white) > 150


def test_act_icons_sugar(qapp):
    m = HeaderContextMenu(0, "Codigo", ["A"])
    m.act_desc.icons(normal=("sort_down.svg", "#00aa00"))
    assert _icon_px(m, "desc", _is_green) > 100


def test_absolute_custom_path(qapp):
    custom = os.path.join(TMP, "icono_custom.svg")
    with open(custom, "w", encoding="utf-8") as f:
        f.write('<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16">'
                '<circle cx="8" cy="8" r="6" fill="#ff8800"/></svg>')
    m = HeaderContextMenu(0, "Codigo", ["A"])
    m.action_icons("clear", normal=custom)
    assert not m._act_clear.icon().isNull()
    assert _icon_px(m, "clear", _is_orange) > 100


def test_invalid_action_and_state(qapp):
    m = HeaderContextMenu(0, "Codigo", ["A"])
    try:
        m.action_icons("nope")
        raise AssertionError("deberia lanzar ValueError")
    except ValueError:
        pass
    try:
        m.action_icons("copy", raro="x")
        raise AssertionError("deberia lanzar ValueError")
    except ValueError:
        pass


def test_precedence_instance_over_table(qapp):
    tbl = {"copy": {"normal": ("clipboard.svg", "#0000ff")}}
    m2 = HeaderContextMenu(0, "Codigo", ["A"], menu_icons=tbl)
    assert _icon_px(m2, "copy", _is_blue) > 100
    m2.action_icons("copy", normal=("clipboard.svg", "#ff0000"))
    assert _icon_px(m2, "copy", _is_red) > 100
    m2.action_icons("copy", normal=None)
    assert _icon_px(m2, "copy", _is_blue) > 100


def test_selected_hover_and_restore(qapp):
    m3 = HeaderContextMenu(0, "Codigo", ["A"])
    m3.action_icons("copy", selected=("clipboard.svg", "#ff00ff"))
    m3._on_action_hovered(m3._act_copy)
    assert _icon_px(m3, "copy", _is_magenta) > 100
    m3._on_action_hovered(m3._act_asc)
    assert _icon_px(m3, "copy", _is_gray) > 100


def test_disabled_explicit_icon(qapp):
    m4 = HeaderContextMenu(0, "Codigo", ["A"])
    m4._act_export.setEnabled(False)
    m4.action_icons("export", disabled=("excel.svg", "#ff0000"))
    assert _icon_px(m4, "export", _is_red) > 100


def test_table_menu_icons_propagation(qapp):
    g = setup_table(columns=[ColumnDef("A", type="text")], data=[["x"]],
                    menu_icons={"copy": {"normal": ("clipboard.svg", "#0000ff")}})
    assert g.menu_icons["copy"]["normal"] == ("clipboard.svg", "#0000ff")
    g.set_menu_icons({"asc": {"checked": "check_white.svg"}})
    assert g.menu_icons["asc"]["checked"] == "check_white.svg"

    captured = []
    orig = HeaderContextMenu.exec
    HeaderContextMenu.exec = lambda self, *a, **k: captured.append(self)
    g._header.logicalIndexAt = lambda p: 0
    try:
        g._header._show_context_menu(QPoint(5, 5))
    finally:
        HeaderContextMenu.exec = orig
    mc = captured[-1]
    assert mc._table_icons["asc"]["checked"] == ("check_white.svg", None)
    assert not mc._act_asc.icon().isNull()
