"""Tests de exportacion a Excel: columnas ocultas, filas filtradas, formatos y estilo."""
import os
import tempfile
from datetime import date, datetime

from openpyxl import load_workbook
from PySide6.QtCore import QPoint, Qt

from haeppycomplements.powergrid import setup_table
from haeppycomplements.powergrid.core.column_def import ColumnDef
from haeppycomplements.powergrid.ui.filter_menu import HeaderContextMenu

TMP = tempfile.gettempdir()


def _grid():
    cols = [ColumnDef("Codigo", type="text", width=100),
            ColumnDef("Valor", type="number", width=100, format="#,##0.00"),
            ColumnDef("Fecha", type="date", width=100, format="dd/MM/yyyy"),
            ColumnDef("Sel", type="checkbox", width=60),
            ColumnDef("Oculta", type="number", width=80)]
    data = [["C", 30.0, "03/01/2025", True, 1.0],
            ["A", 10.5, "01/01/2025", False, 2.0],
            ["B", 20.0, "02/01/2025", True, 3.0]]
    g = setup_table(columns=cols, data=data, filters=True,
                    filter_type="both", sortable=True)
    g.show()
    return g


def test_excel_export_content(qapp):
    g = _grid()
    for _ in range(5):
        qapp.processEvents()
    g._header.hideSection(4)
    g._proxy.set_text_filter(1, ">=", "20")
    for _ in range(5):
        qapp.processEvents()
    assert g.proxy.rowCount() == 2

    path = os.path.join(TMP, "export_test.xlsx")
    result = g.export_excel(path=path, open_file=False)
    assert result == path and os.path.exists(path)

    wb = load_workbook(path)
    ws = wb.active
    assert ws.title == "Export" and ws.sheet_view.showGridLines is False

    # Solo columnas visibles.
    headers = [ws.cell(row=1, column=i).value for i in range(1, 6)]
    assert headers == ["Codigo", "Valor", "Fecha", "Sel", None]

    # Solo filas visibles (filtradas): C y B.
    vals = [ws.cell(row=r, column=1).value for r in range(2, 5)]
    assert vals == ["C", "B", None]

    c_valor = ws.cell(row=2, column=2)
    assert isinstance(c_valor.value, (int, float)) and not isinstance(c_valor.value, bool)
    assert c_valor.value == 30.0 and c_valor.number_format == "#,##0.00"

    c_fecha = ws.cell(row=2, column=3)
    assert isinstance(c_fecha.value, (date, datetime))
    assert str(c_fecha.value)[:10] == "2025-01-03"
    assert c_fecha.number_format == "DD/MM/YYYY"

    c_sel = ws.cell(row=2, column=4)
    assert c_sel.value == "Verdadero" and c_sel.alignment.horizontal == "center"

    # Estilo: cabecera de marca + zebra.
    c_h = ws.cell(row=1, column=1)
    assert c_h.fill.fgColor.rgb.endswith("7A8396") or c_h.fill.fgColor.rgb == "007A8396"
    assert c_h.font.bold is True
    assert "FAFCFC" in ws.cell(row=2, column=1).fill.fgColor.rgb
    assert "F6F7F8" in ws.cell(row=3, column=1).fill.fgColor.rgb

    assert ws.column_dimensions["A"].width > 5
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


def test_excel_menu_action_and_signal(qapp):
    m = HeaderContextMenu(0, "Codigo", ["A", "B", "C"])
    assert m._act_export.isEnabled()
    assert m._act_export.text() == "Exportar a Excel..."
    emitted = []
    m.exportExcelRequested.connect(lambda: emitted.append(True))
    m._act_export.trigger()
    assert emitted == [True]

    # La senal del popup llega a export_excel con dialogo.
    g2 = setup_table(columns=[ColumnDef("A", type="text")], data=[["x"], ["y"]],
                     filters=True)
    captured = []
    orig_exec = HeaderContextMenu.exec
    HeaderContextMenu.exec = lambda self, *a, **k: captured.append(self)
    orig_idx = g2._header.logicalIndexAt
    g2._header.logicalIndexAt = lambda p: 0
    try:
        g2._header._show_context_menu(QPoint(5, 5))
    finally:
        HeaderContextMenu.exec = orig_exec
        g2._header.logicalIndexAt = orig_idx

    from PySide6.QtWidgets import QFileDialog
    conn = captured[-1]
    orig_get = QFileDialog.getSaveFileName
    QFileDialog.getSaveFileName = staticmethod(
        lambda *a, **k: (os.path.join(TMP, "menu_export.xlsx"), "xlsx"))
    try:
        conn.exportExcelRequested.emit()
    finally:
        QFileDialog.getSaveFileName = orig_get
    assert os.path.exists(os.path.join(TMP, "menu_export.xlsx"))
    os.remove(os.path.join(TMP, "menu_export.xlsx"))
