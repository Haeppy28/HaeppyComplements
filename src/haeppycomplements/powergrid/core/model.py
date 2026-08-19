"""TableModel - Modelo de datos para PowerGrid."""

from datetime import date
from PySide6.QtCore import Qt, QAbstractTableModel, QModelIndex
from PySide6.QtGui import QBrush, QColor


class TableModel(QAbstractTableModel):
    """Modelo de datos personalizado para la tabla."""

    def __init__(self, columns, data=None, parent=None):
        super().__init__(parent)
        self._columns = columns  # Lista de ColumnDef
        self._data = data if data else []

        # Índices de columnas por tipo
        self.editable_cols = {i for i, c in enumerate(columns) if c.editable}
        self.checkbox_cols = {i for i, c in enumerate(columns) if c.type == "checkbox"}
        self.date_cols = {i for i, c in enumerate(columns) if c.type == "date"}
        self.number_cols = {i for i, c in enumerate(columns) if c.type == "number"}
        self.combo_cols = {i for i, c in enumerate(columns) if c.type == "combo"}

    def rowCount(self, parent=QModelIndex()):
        return len(self._data)

    def columnCount(self, parent=QModelIndex()):
        return len(self._columns)

    def get_column(self, col):
        """Retorna el ColumnDef de una columna."""
        if 0 <= col < len(self._columns):
            return self._columns[col]
        return None

    def get_headers(self):
        """Retorna lista de nombres de columnas."""
        return [c.name for c in self._columns]

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        col = index.column()
        row = index.row()
        if row >= len(self._data) or col >= len(self._columns):
            return None

        value = self._data[row][col]
        col_def = self._columns[col]

        # Checkbox
        if col in self.checkbox_cols:
            if role == Qt.ItemDataRole.CheckStateRole:
                return Qt.CheckState.Checked if value else Qt.CheckState.Unchecked
            return None

        if role in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.EditRole):
            if col in self.number_cols and isinstance(value, (int, float)):
                fmt = col_def.format or "#,##0.00"
                try:
                    return f"{value:{fmt.replace('#,##0', '').replace('0', '').strip() or '.2f'}}"
                except:
                    return f"{value:,.2f}"
            return str(value) if value is not None else ""

        if role == Qt.ItemDataRole.ForegroundRole and col_def.foreground:
            if callable(col_def.foreground):
                return QBrush(QColor(col_def.foreground(self._data[row])))
            return QBrush(QColor(col_def.foreground))

        if role == Qt.ItemDataRole.BackgroundRole and col_def.background:
            if callable(col_def.background):
                return QBrush(QColor(col_def.background(self._data[row])))
            return QBrush(QColor(col_def.background))

        if role == Qt.ItemDataRole.TextAlignmentRole:
            if col in self.number_cols:
                return Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
            if col in self.checkbox_cols:
                return Qt.AlignmentFlag.AlignCenter
            if col_def.alignment == "center":
                return Qt.AlignmentFlag.AlignCenter
            if col_def.alignment == "right":
                return Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter

        return None

    def setData(self, index, value, role=Qt.ItemDataRole.EditRole):
        if not index.isValid():
            return False
        col = index.column()
        row = index.row()

        if col in self.checkbox_cols and role == Qt.ItemDataRole.CheckStateRole:
            # Nota: Qt.CheckState es un enum.Enum plano (no IntEnum) en PySide6,
            # por lo que `value == Qt.CheckState.Checked` es siempre False cuando
            # value llega como int (0/2). Normalizamos con .value.
            state = getattr(value, "value", value)
            self._data[row][col] = (state == Qt.CheckState.Checked.value)
            self.dataChanged.emit(index, index, [role])
            return True

        if role == Qt.ItemDataRole.EditRole:
            col_def = self._columns[col]
            if col in self.number_cols:
                try:
                    self._data[row][col] = float(str(value).replace(",", ""))
                except ValueError:
                    return False
            elif col in self.date_cols:
                self._data[row][col] = str(value)
            else:
                self._data[row][col] = str(value)
            self.dataChanged.emit(index, index, [role])
            return True

        return False

    def set_all_checkbox(self, col, checked):
        """Marca o desmarca todas las filas de una columna checkbox.

        Returns:
            True si hubo cambios; False si no (o si la columna no es checkbox).
        """
        if col not in self.checkbox_cols:
            return False
        checked = bool(checked)
        changed = False
        for row in range(len(self._data)):
            if bool(self._data[row][col]) != checked:
                self._data[row][col] = checked
                changed = True
        if changed and self._data:
            top = self.index(0, col)
            bottom = self.index(len(self._data) - 1, col)
            self.dataChanged.emit(top, bottom, [Qt.ItemDataRole.CheckStateRole])
        return changed

    def flags(self, index):
        if not index.isValid():
            return Qt.ItemFlag.NoItemFlags
        col = index.column()
        flags = Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable
        if col in self.checkbox_cols:
            if self._columns[col].checkable:
                flags |= Qt.ItemFlag.ItemIsUserCheckable
            if col in self.editable_cols:
                flags |= Qt.ItemFlag.ItemIsEditable
        if col in self.editable_cols:
            flags |= Qt.ItemFlag.ItemIsEditable
        return flags

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return self._columns[section].name if section < len(self._columns) else ""
        return None

    def get_raw_value(self, row, col):
        """Obtiene el valor sin formato."""
        if 0 <= row < len(self._data) and 0 <= col < len(self._columns):
            return self._data[row][col]
        return None

    def appendRow(self, row_data=None):
        if row_data is None:
            row_data = [""] * self.columnCount()
            for c in self.date_cols:
                if c < len(row_data):
                    row_data[c] = date.today().strftime("%d/%m/%Y")
            for c in self.checkbox_cols:
                if c < len(row_data):
                    row_data[c] = False
            for c in self.number_cols:
                if c < len(row_data):
                    row_data[c] = 0.0
        self.beginInsertRows(QModelIndex(), self.rowCount(), self.rowCount())
        self._data.append(row_data)
        self.endInsertRows()

    def removeRow(self, row, parent=QModelIndex()):
        if 0 <= row < self.rowCount():
            self.beginRemoveRows(parent, row, row)
            del self._data[row]
            self.endRemoveRows()
            return True
        return False

    def set_all_rows(self, rows):
        """Reemplaza todos los datos en bloque (resetea el modelo).

        Mas rapido que removeRows + appendRow para cargar muchos datos.
        """
        self.beginResetModel()
        self._data = [list(r) for r in rows]
        self.endResetModel()

    def get_data_copy(self):
        return [list(row) for row in self._data]