"""Excel export: visible columns in visual order, filtered rows, typed cells, styling."""
import datetime as dt
import os
import tempfile

from openpyxl import load_workbook
from PySide6.QtGui import QGuiApplication

from haeppycomplements.powergrid import ColumnDef, PowerGrid
from haeppycomplements.powergrid.features.excel_export import _qt_date_format_to_excel

TMP = tempfile.gettempdir()


def _grid():
    cols = [ColumnDef("code", "Codigo", width=100),
            ColumnDef("val", "Valor", type="number", width=100, format="$#,##0.00"),
            ColumnDef("date", "Fecha", type="date", width=100),
            ColumnDef("when", "Hora", type="datetime", width=140),
            ColumnDef("sel", "Sel", type="checkbox", width=60),
            ColumnDef("hid", "Oculta", type="number", width=80)]
    D = dt.datetime
    rows = [{"code": "C", "val": 30.0, "date": dt.date(2025, 1, 3), "when": D(2025, 1, 3, 15, 5),
             "sel": True, "hid": 1.0},
            {"code": "A", "val": 10.5, "date": dt.date(2025, 1, 1), "when": D(2025, 1, 1, 9, 0),
             "sel": False, "hid": 2.0},
            {"code": "B", "val": 20.0, "date": dt.date(2025, 1, 2), "when": D(2025, 1, 2, 0, 0),
             "sel": True, "hid": 3.0}]
    g = PowerGrid(cols, rows, debounce_ms=10)
    g.show()
    return g


def test_excel_export_content(qapp):
    g = _grid()
    g.set_column_visible("hid", False)
    g.move_column("val", 0)                        # visual order: Valor, Codigo, ...
    g.set_filter("val", "ge", "20")
    g.sort_by("code", "asc")
    assert g.visible_row_count() == 2

    path = os.path.join(TMP, "export_test.xlsx")
    result = g.export_excel(path=path, open_file=False)
    assert result == path and os.path.exists(path)

    ws = load_workbook(path).active
    assert ws.title == "Export" and ws.sheet_view.showGridLines is False

    headers = [ws.cell(row=1, column=i).value for i in range(1, 7)]
    assert headers == ["Valor", "Codigo", "Fecha", "Hora", "Sel", None]   # visible, visual order

    codes = [ws.cell(row=r, column=2).value for r in range(2, 5)]
    assert codes == ["B", "C", None]                                      # filtered, sorted

    c_val = ws.cell(row=3, column=1)
    assert c_val.value == 30.0 and not isinstance(c_val.value, bool)
    assert c_val.number_format == "$#,##0.00" and c_val.alignment.horizontal == "right"

    c_date = ws.cell(row=3, column=3)
    assert isinstance(c_date.value, (dt.date, dt.datetime)) and str(c_date.value)[:10] == "2025-01-03"
    assert c_date.number_format == "DD/MM/YYYY"

    c_when = ws.cell(row=3, column=4)
    assert isinstance(c_when.value, dt.datetime) and c_when.value.hour == 15
    assert c_when.number_format == "DD/MM/YYYY h:mm AM/PM"

    c_sel = ws.cell(row=3, column=5)
    assert c_sel.value == "Verdadero" and c_sel.alignment.horizontal == "center"

    # header styled with the header tokens, zebra with the zebra token
    t = g.tokens()
    head = ws.cell(row=1, column=1)
    assert head.fill.fgColor.rgb[-6:] == t["header_bg"].lstrip("#").upper()
    assert head.font.bold is True and head.font.color.rgb[-6:] == t["header_text"].lstrip("#").upper()
    assert ws.cell(row=2, column=1).fill.fgColor.rgb[-6:] == t["surface"].lstrip("#").upper()
    assert ws.cell(row=3, column=1).fill.fgColor.rgb[-6:] == t["zebra"].lstrip("#").upper()
    assert ws.column_dimensions["A"].width >= 8
    os.remove(path)


def test_excel_save_dialog(qapp, monkeypatch):
    g = _grid()
    monkeypatch.setattr(
        "PySide6.QtWidgets.QFileDialog.getSaveFileName",
        staticmethod(lambda *a, **k: (os.path.join(TMP, "dialog_test.xlsx"), "xlsx")))
    r2 = g.export_excel(save_dialog=True, open_file=False)
    assert r2 and os.path.exists(r2) and r2.endswith("dialog_test.xlsx")
    os.remove(r2)
    monkeypatch.setattr(
        "PySide6.QtWidgets.QFileDialog.getSaveFileName",
        staticmethod(lambda *a, **k: ("", "")))
    assert g.export_excel(save_dialog=True, open_file=False) is None


def test_excel_menu_actions_trigger_dialog_export(qapp, monkeypatch):
    g = _grid()
    target = os.path.join(TMP, "menu_export.xlsx")
    monkeypatch.setattr(
        "PySide6.QtWidgets.QFileDialog.getSaveFileName",
        staticmethod(lambda *a, **k: (target, "xlsx")))
    monkeypatch.setattr("haeppycomplements.powergrid.features.excel_export.open_excel_file",
                        lambda p: None)
    menu = g.build_column_menu(0)
    assert menu.act_export.text() == "Exportar a Excel" and menu.act_export.isEnabled()
    menu.act_export.trigger()
    assert os.path.exists(target)
    os.remove(target)
    opt = [a for a in g.build_options_menu().actions() if a.text() == "Exportar tabla a Excel"][0]
    opt.trigger()
    assert os.path.exists(target)
    os.remove(target)


def test_excel_date_format_conversion():
    assert _qt_date_format_to_excel("dd/MM/yyyy") == "DD/MM/YYYY"
    assert _qt_date_format_to_excel("yyyy-MM-dd") == "YYYY-MM-DD"
    assert _qt_date_format_to_excel("dd/MM/yyyy HH:mm") == "DD/MM/YYYY HH:mm"
    assert _qt_date_format_to_excel("dd/MM/yyyy h:mm a") == "DD/MM/YYYY h:mm AM/PM"
    assert _qt_date_format_to_excel("HH:mm:ss") == "HH:mm:ss"


def test_copy_table_tsv(qapp):
    g = _grid()
    g.set_column_visible("hid", False)
    g.set_filter("val", "ge", "20")
    g.sort_by("code", "asc")
    g.copy_table()
    lines = QGuiApplication.clipboard().text().split("\n")
    assert lines[0] == "Codigo\tValor\tFecha\tHora\tSel"
    assert lines[1] == "B\t$20,00\t02/01/2025\t02/01/2025 12:00 a. m.\tVerdadero"
    assert lines[2] == "C\t$30,00\t03/01/2025\t03/01/2025 3:05 p. m.\tVerdadero"
    assert len(lines) == 3
    g.copy_table(only_visible=False)
    all_lines = QGuiApplication.clipboard().text().split("\n")
    assert len(all_lines) == 4 and all_lines[1].startswith("C\t")      # source order
    g.move_column("sel", 0)
    g.copy_table()
    assert QGuiApplication.clipboard().text().split("\n")[0].startswith("Sel\t")


def test_plain_call_retains_flat_layout(qapp, tmp_path):
    from haeppycomplements.powergrid import GroupConfig
    g = PowerGrid([ColumnDef("key"), ColumnDef("n", type="number", summary="sum")],
                  [["A", 42]], summary=True, grouping=GroupConfig(["key"]))
    ws = load_workbook(g.export_excel(tmp_path / "legacy.xlsx", open_file=False)).active
    assert ws.max_row == 2 and ws["B2"].value == 42
