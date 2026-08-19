"""Delegados personalizados para edición por tipo de columna."""

from PySide6.QtWidgets import QStyledItemDelegate, QDateEdit, QLineEdit, QComboBox
from PySide6.QtCore import Qt, QDate


class DateDelegate(QStyledItemDelegate):
    def createEditor(self, parent, option, index):
        editor = QDateEdit(parent)
        editor.setCalendarPopup(True)
        editor.setDisplayFormat("dd/MM/yyyy")
        return editor

    def setEditorData(self, editor, index):
        value = index.data(Qt.ItemDataRole.DisplayRole)
        try:
            parts = str(value).split("/")
            d = QDate(int(parts[2]), int(parts[1]), int(parts[0]))
            editor.setDate(d)
        except Exception:
            editor.setDate(QDate.currentDate())

    def setModelData(self, editor, model, index):
        model.setData(index, editor.date().toString("dd/MM/yyyy"))


class NumberDelegate(QStyledItemDelegate):
    def createEditor(self, parent, option, index):
        editor = QLineEdit(parent)
        editor.setAlignment(Qt.AlignmentFlag.AlignRight)
        return editor

    def setEditorData(self, editor, index):
        value = index.data(Qt.ItemDataRole.EditRole)
        editor.setText(str(value))

    def setModelData(self, editor, model, index):
        text = editor.text().strip()
        try:
            value = float(text.replace(",", ""))
            model.setData(index, value)
        except ValueError:
            pass


class ComboDelegate(QStyledItemDelegate):
    def __init__(self, items, parent=None):
        super().__init__(parent)
        self._items = items

    def createEditor(self, parent, option, index):
        editor = QComboBox(parent)
        editor.addItems(self._items)
        editor.setEditable(True)
        return editor

    def setEditorData(self, editor, index):
        value = index.data(Qt.ItemDataRole.DisplayRole)
        idx = editor.findText(str(value))
        if idx >= 0:
            editor.setCurrentIndex(idx)
        else:
            editor.setCurrentText(str(value))

    def setModelData(self, editor, model, index):
        model.setData(index, editor.currentText())