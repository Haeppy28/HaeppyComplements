"""Flat presentation over FilterProxyModel. Only details map to source indexes."""
from PySide6.QtCore import QAbstractProxyModel, QModelIndex, Qt


class GroupProxyModel(QAbstractProxyModel):
    def __init__(self, grid):
        super().__init__(grid)
        self.engine = grid._groups
        self.entries = []
        self.positions = {}
        self.setSourceModel(grid.proxy)

    def rebuild(self):
        entries = list(self.engine.flatten())
        self.beginResetModel()
        self.entries = entries
        self.positions = {src: i for i, (kind, src) in enumerate(entries) if kind == "data"}
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.entries)

    def columnCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else self.sourceModel().columnCount()

    def index(self, row, column, parent=QModelIndex()):
        if parent.isValid() or not 0 <= row < len(self.entries) or not 0 <= column < self.columnCount():
            return QModelIndex()
        return self.createIndex(row, column)

    def parent(self, index):
        return QModelIndex()

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        return self.sourceModel().headerData(section, orientation, role)

    def source_row(self, row):
        if 0 <= row < len(self.entries):
            kind, ref = self.entries[row]
            if kind == "data":
                return ref
        return -1

    def proxy_row(self, src):
        return self.positions.get(src, -1)

    def mapToSource(self, index):
        if not index.isValid():
            return QModelIndex()
        src = self.source_row(index.row())
        if src < 0:
            return QModelIndex()
        proxy = self.sourceModel()
        return proxy.index(proxy.proxy_row(src), index.column())

    def mapFromSource(self, index):
        if not index.isValid():
            return QModelIndex()
        return self.index(self.proxy_row(self.sourceModel().source_row(index.row())), index.column())

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid() or index.row() >= len(self.entries):
            return None
        kind, ref = self.entries[index.row()]
        if kind == "data":
            return self.mapToSource(index).data(role)
        if role == Qt.ToolTipRole and self.engine.grid.get_paging().mode != "none":
            return ("Subtotales del conjunto filtrado" if self.engine.grid.get_paging().summary_scope == "filtered"
                    else "Subtotales de los registros cargados")
        if role == Qt.DisplayRole:
            if index.column() == 0:
                return self.engine.titles.get(ref)
            key = self.engine.grid.model.get_column(index.column()).key
            return self.engine.labels.get(ref, {}).get(key)
        return None

    def flags(self, index):
        source = self.mapToSource(index)
        return source.flags() if source.isValid() else Qt.NoItemFlags

    def setData(self, index, value, role=Qt.EditRole):
        source = self.mapToSource(index)
        return source.isValid() and self.sourceModel().setData(source, value, role)
