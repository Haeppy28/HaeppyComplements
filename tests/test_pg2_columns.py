"""Column visibility, order, reset and the options menu / Columnas panel."""
from PySide6.QtWidgets import QCheckBox, QScrollArea

from haeppycomplements.powergrid import ColumnDef, PowerGrid
from haeppycomplements.powergrid.ui import options_menu

from pg_helpers import pump, users_columns, users_grid


def test_hide_and_show_column(qapp):
    g = users_grid(qapp)
    g.set_column_visible("name", False)
    assert not g.column_visible("name")
    assert g.header.isSectionHidden(1)
    assert g.column_counts() == (4, 5)
    g.set_column_visible("name", True)
    assert g.column_visible("name") and g.column_counts() == (5, 5)


def test_non_hideable_column_cannot_be_hidden(qapp):
    g = users_grid(qapp)
    g.set_column_visible("user", False)
    assert g.column_visible("user")


def test_show_all_and_reset(qapp):
    g = users_grid(qapp)
    g.set_column_visible("name", False)
    g.set_column_visible("state", False)
    g.show_all_columns()
    assert g.column_counts() == (5, 5)
    g.set_column_visible("profile", False)
    g.move_column("last", 0)
    g.header.resizeSection(1, 333)
    g.reset_columns()
    assert g.visual_order() == ["user", "name", "profile", "state", "last"]
    assert g.column_visible("profile")
    assert g.header.sectionSize(1) == 150


def test_initially_hidden_column(qapp):
    cols = [ColumnDef("a"), ColumnDef("b", visible=False), ColumnDef("c")]
    g = PowerGrid(cols, [])
    assert not g.column_visible("b") and g.column_counts() == (2, 3)
    g.show_all_columns()
    g.set_column_visible("b", False)
    g.reset_columns()
    assert not g.column_visible("b")


def test_move_column_and_visual_order(qapp):
    g = users_grid(qapp)
    g.move_column("last", 0)
    assert g.visual_order() == ["last", "user", "name", "profile", "state"]
    g.move_column("user", 4)
    assert g.visual_order() == ["last", "name", "profile", "state", "user"]
    g.move_column("name", 99)     # clamped
    assert g.visual_order()[-1] == "name"


def test_min_width_is_enforced(qapp):
    g = users_grid(qapp)
    g.header.resizeSection(1, 5)
    pump(qapp)
    assert g.header.sectionSize(1) == 40


def test_stretch_column_takes_remaining_width(qapp):
    cols = [ColumnDef("a", width=100), ColumnDef("b", stretch=True)]
    g = PowerGrid(cols, [])
    g.resize(600, 200)
    g.show()
    pump(qapp, 8)
    assert g.header.sectionSize(1) > 300


def test_options_menu_items_and_columns_label(qapp):
    g = users_grid(qapp)
    g.set_column_visible("name", False)
    menu = g.build_options_menu()
    texts = [a.text() for a in menu.actions() if a.text()]
    assert texts == ["Copiar la tabla al portapapeles", "Exportar tabla a Excel", "Opciones de Excel",
                     "Ocultar filtros", "Quitar todos los filtros", "Columnas (4/5)  ›"]
    clear = [a for a in menu.actions() if a.text() == "Quitar todos los filtros"][0]
    assert not clear.isEnabled()
    g.set_filter("name", "contains", "x")
    menu = g.build_options_menu()
    clear = [a for a in menu.actions() if a.text() == "Quitar todos los filtros"][0]
    assert clear.isEnabled()
    clear.trigger()
    assert not g.has_filters()
    g.set_filters_visible(False)
    assert "Mostrar filtros" in [a.text() for a in g.build_options_menu().actions()]


def test_options_menu_summary_entry_only_with_summary(qapp):
    g = users_grid(qapp, summary=True)
    labels = [a.text() for a in g.build_options_menu().actions()]
    assert "Ocultar resumen" in labels
    [a for a in g.build_options_menu().actions() if a.text() == "Ocultar resumen"][0].trigger()
    assert not g.summary_visible()
    assert "Mostrar resumen" in [a.text() for a in g.build_options_menu().actions()]


def test_export_disabled_without_openpyxl(qapp, monkeypatch):
    monkeypatch.setattr(options_menu, "openpyxl_available", lambda: False)
    g = users_grid(qapp)
    export = [a for a in g.build_options_menu().actions()
              if a.text() == "Exportar tabla a Excel"][0]
    assert not export.isEnabled() and export.toolTip() == "Instala openpyxl para exportar"


def test_options_menu_opens_from_button(qapp):
    g = users_grid(qapp)
    g.header.options_button.click()
    pump(qapp)
    assert g._options_popup is not None and g._options_popup.isVisible()
    g._options_popup.close()


def test_columns_panel_layout_and_toggling(qapp):
    g = users_grid(qapp)
    g.move_column("last", 1)
    panel = g.build_columns_panel()
    assert panel.back_button.text().strip().endswith("Columnas")
    assert panel.show_all_button.text() == "Mostrar todas"
    assert panel.reset_button.text() == "Restablecer"
    assert list(panel.checkboxes) == g.visual_order()          # current visual order
    fixed = panel.checkboxes["user"]
    assert fixed.text() == "Usuario · fija" and fixed.isChecked() and not fixed.isEnabled()
    assert panel.findChild(QScrollArea) is None
    panel.checkboxes["name"].setChecked(False)                 # applies immediately
    assert not g.column_visible("name")
    panel.show_all_button.click()
    assert g.column_visible("name") and panel.checkboxes["name"].isChecked()
    g.move_column("state", 0)
    panel.reset_button.click()
    assert g.visual_order()[0] == "user"
    labels = [l.text() for l in panel.findChildren(options_menu.QLabel)]
    assert "Arrastra un encabezado para cambiar el orden." in labels


def test_columns_panel_back_and_scroll_for_many_columns(qapp):
    cols = [ColumnDef(f"c{i}", f"Col {i}") for i in range(20)]
    g = PowerGrid(cols, [])
    panel = g.build_columns_panel()
    assert panel.findChild(QScrollArea) is not None
    called = []
    panel.backRequested.connect(lambda: called.append(1))
    panel.back_button.click()
    assert called == [1]


def test_columns_item_opens_panel(qapp):
    g = users_grid(qapp)
    menu = g.build_options_menu()
    [a for a in menu.actions() if a.text().startswith("Columnas")][0].trigger()
    pump(qapp)
    assert isinstance(g._options_popup, options_menu.ColumnsPanel)
    assert g._options_popup.isVisible()
    g._options_popup.close()
