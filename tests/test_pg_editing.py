from PySide6.QtCore import Qt
from haeppycomplements.powergrid import ColumnDef, PowerGrid


def test_conditional_checkbox_batch(qapp):
    g = PowerGrid([ColumnDef("allowed", "Permiso"),
                   ColumnDef("ok", "Sí", type="checkbox", editable_if=lambda r: r["allowed"])],
                  [[True, False], [False, False], [True, False]], track_changes=True)
    m = g.model
    assert not m.flags(m.index(1, 1)) & Qt.ItemFlag.ItemIsUserCheckable
    assert not m.setData(m.index(0, 0), False)
    assert m.set_all_checkbox(1, True)
    assert g.changed_cells() == [(0, "ok"), (2, "ok")]
    assert not m.setData(m.index(1, 1), 2, Qt.ItemDataRole.CheckStateRole)
    g.revert_changes()
    assert all(not row[1] for row in g.rows())


def test_editable_if_and_rows(qapp):
    g = PowerGrid([ColumnDef("name", "Nombre", editable=True,
                             editable_if=lambda row: row["name"] != "Fijo")],
                  [["Fijo"], ["Libre"]], editable=True, track_changes=True)
    m = g.model
    assert not m.flags(m.index(0, 0)) & Qt.ItemFlag.ItemIsEditable
    assert not m.setData(m.index(0, 0), "Cambio")
    assert m.setData(m.index(1, 0), "Fijo")
    g.revert_row(1)
    assert g.rows()[1] == ["Libre"]


def test_editor_and_export_keep_last_valid_value(qapp, tmp_path):
    from openpyxl import load_workbook
    from PySide6.QtWidgets import QStyleOptionViewItem

    grid = PowerGrid([ColumnDef("rate", "Comisión", type="number", maximum=1,
                                editable=True, format="0.00 %", summary="sum")],
                     [[.04]], editable=True, track_changes=True, summary=True)
    table = grid.table_view
    index = grid.proxy.index(0, 0)
    delegate = table.itemDelegate()
    editor = delegate.createEditor(table, QStyleOptionViewItem(), index)
    editor.setText("1,10")
    delegate.setModelData(editor, grid.proxy, index)
    assert grid.has_errors() and not grid.has_changes()
    assert grid.summary_value("rate") == "4,00 %"
    path = tmp_path / "rates.xlsx"
    grid.export_excel(path=str(path), open_file=False)
    book = load_workbook(path)
    assert book.active.cell(2, 1).value == .04
    book.close()
    editor.setText("0,06")
    delegate.setModelData(editor, grid.proxy, index)
    assert grid.has_changes() and not grid.has_errors()
    assert grid.summary_value("rate") == "6,00 %"


def test_readonly_object_does_not_record_a_phantom_change(qapp):
    class Locked:
        @property
        def value(self):
            return "Base"

    grid = PowerGrid([ColumnDef("value", "Valor", editable=True)], [Locked()],
                     editable=True, track_changes=True)
    assert not grid.model.setData(grid.model.index(0, 0), "Prueba")
    assert not grid.has_changes()
    assert grid.current_value(0, "value") == "Base"
