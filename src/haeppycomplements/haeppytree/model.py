from PySide6.QtCore import Qt, QAbstractItemModel, QModelIndex
from .nodes import index_nodes
from .checks import recalculate


class TreeModel(QAbstractItemModel):
    def __init__(self, parent):
        super().__init__(parent)
        self.owner = parent
        self.roots = []
        self.nodes, self.parents, self.rows = {}, {}, {}

    def load(self, roots):
        indexed = index_nodes(roots)
        self.beginResetModel()
        self.roots = roots
        self.nodes, self.parents, self.rows = indexed
        for node in self.nodes.values():
            if node.droppable is None:
                node.droppable = bool(node.children)
        recalculate(self.nodes.values())
        self.endResetModel()

    def at(self, node):
        return self.createIndex(self.rows[node], 0, node) if node else QModelIndex()

    def parent(self, index):
        return self.at(self.parents.get(index.internalPointer())) if index.isValid() else QModelIndex()

    def columnCount(self, parent=QModelIndex()):
        return 1

    def rowCount(self, parent=QModelIndex()):
        return len(parent.internalPointer().children if parent.isValid() else self.roots)

    def index(self, row, column, parent=QModelIndex()):
        if not self.hasIndex(row, column, parent):
            return QModelIndex()
        return self.createIndex(row, column, (parent.internalPointer().children if parent.isValid() else self.roots)[row])

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        n = index.internalPointer()
        if role == Qt.DisplayRole:
            return n.text
        if role == Qt.UserRole:
            return n.id
        if role == Qt.ToolTipRole:
            return n.tooltip or f"{n.text} · {n.id}"
        if role == Qt.CheckStateRole and n.checkable and self.owner.checks:
            return n.state
        return None

    def flags(self, index):
        if not index.isValid():
            return Qt.NoItemFlags
        n = index.internalPointer()
        if not n.enabled:
            return Qt.NoItemFlags
        flags = Qt.ItemIsSelectable | Qt.ItemIsEnabled
        if n.draggable and self.parents[n]:
            flags |= Qt.ItemIsDragEnabled
        if n.droppable:
            flags |= Qt.ItemIsDropEnabled
        return flags

    def supportedDropActions(self):
        return Qt.MoveAction
