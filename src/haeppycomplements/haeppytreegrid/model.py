from PySide6.QtCore import QModelIndex, Qt
from ..haeppytree.nodes import index_nodes, descendants
from ..haeppytree.checks import recalculate
from ..haeppytree.model import TreeModel
from ..powergrid.core.model import TableModel
from ..powergrid.core.proxy import FilterProxyModel


class RuleValues:
    """Resolve errors to the node even when a business column is a key."""
    def __init__(self, model):
        self.row_key = model.records.__getitem__
        self.interpreted = model.values.interpreted
        self.interpreted_row = model.values.interpreted_row


class GridModel(TreeModel):
    """The tree owns the hierarchy. PowerGrid caches only scalar column values."""
    def __init__(self, owner):
        super().__init__(owner)
        self.ordered = {}
        self.records = []
        self.positions = {}
        self.values = TableModel(owner._columns, parent=self)
        self.values.formattingError.connect(owner.formattingError)
        self.proxy = FilterProxyModel(self)
        self.proxy.setSourceModel(self.values)
        self.branches = TableModel(owner._columns, parent=self)
        self.branches.formattingError.connect(owner.formattingError)
        self.branch_rows = {}
        self.totals = {}

    def load(self, roots):
        self.ordered.clear()
        self.branch_rows.clear()
        self.totals.clear()
        super().load(roots)
        self.records = [n for n in self.nodes.values() if not n.branch]
        self.rule_values = RuleValues(self)
        self.positions = {n:i for i,n in enumerate(self.records)}
        for node in self.records:
            self.owner._calculate(node)
        self.values.set_rows([self.record(n) for n in self.records])

    def hasChildren(self, parent=QModelIndex()):
        if parent.isValid() and parent.column()==0 and self.owner._lazy and self.owner._lazy.cfg.enabled:
            n = parent.internalPointer()
            if n.branch:
                return bool(n.children or self.owner.has_more(n.id))
        return super().hasChildren(parent)

    def splice(self,parent,start,items):
        """Replace a suffix without resetting the two tree views."""
        children = parent.children if parent else self.roots
        removed = [n for root in children[start:] for n in descendants(root)]
        current = self.owner.get_selected_node()
        if self.ordered:
            self.beginResetModel()
            self.ordered.clear()
            for n in [None]+list(self.branch_rows):
                for i,c in enumerate(n.children if n else self.roots):
                    self.rows[c]=i
            self.endResetModel()
        index = self.at(parent)
        if removed:
            self.beginRemoveRows(index,start,len(children)-1)
            del children[start:]
            for n in removed:
                del self.nodes[n.id], self.parents[n], self.rows[n]
            self.endRemoveRows()
        if items:
            nodes,parents,rows = index_nodes(items)
            for n in nodes.values():
                if n.droppable is None:
                    n.droppable = bool(n.children)
                if parents[n] is None:
                    parents[n] = parent
                    rows[n] += start
                if not n.branch:
                    self.owner._calculate(n)
            self.beginInsertRows(index,start,start+len(items)-1)
            children.extend(items)
            self.nodes.update(nodes)
            self.parents.update(parents)
            self.rows.update(rows)
            self.endInsertRows()
        recalculate(self.nodes.values())
        if removed:
            self.records = [n for n in self.nodes.values() if not n.branch]
            self.positions = {n:i for i,n in enumerate(self.records)}
            self.rule_values = RuleValues(self)
            self.values.set_rows([self.record(n) for n in self.records])
        elif items:
            block = [n for n in nodes.values() if not n.branch]
            self.positions.update((n,i) for i,n in enumerate(block,len(self.records)))
            self.records.extend(block)
            if block:
                self.values.receive_page([self.record(n) for n in block], _Append(), True)
                self.values.page_edits = None
        if current in self.rows and self.owner.get_selected_node() is not current:
            self.owner.view.setCurrentIndex(self.at(current))
        self.dirty_branches = set(self.owner.get_path(parent.id)) if parent else set()
        return removed

    def record(self, node):
        data = dict(node.data or {})
        data[self.owner.tree_column] = node.text
        return data

    def cell(self, node, col):
        if not col:
            return node.text
        key = self.owner._columns[col].key
        if node.branch:
            return self.totals.get(node,{}).get(key,(node.data or {}).get(key))
        return (node.data or {}).get(key)

    def columnCount(self, parent=QModelIndex()):
        return len(self.owner._columns)

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.column()>0 else super().rowCount(parent)

    def siblings(self, parent):
        return self.ordered.get(parent, parent.children if parent else self.roots)

    def index(self, row, column, parent=QModelIndex()):
        if not self.hasIndex(row,column,parent):
            return QModelIndex()
        return self.createIndex(row,column,self.siblings(parent.internalPointer())[row])

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole and 0 <= section < self.columnCount():
            return self.owner._columns[section].title
        return None

    def flags(self, index):
        flags = super().flags(index)
        if not self.owner.movement_available():
            flags &= ~(Qt.ItemIsDragEnabled | Qt.ItemIsDropEnabled)
        if index.isValid() and self.owner._can_edit(index.internalPointer(),index.column()):
            flags |= Qt.ItemIsEditable
        return flags

    def setData(self, index, value, role=Qt.EditRole):
        if not index.isValid() or role != Qt.EditRole:
            return False
        key = self.owner._columns[index.column()].key
        return self.owner.set_cell_value(index.internalPointer().id, key, value)

    def data(self, index, role=Qt.DisplayRole):
        if index.isValid() and role == Qt.EditRole:
            return self.cell(index.internalPointer(),index.column())
        if not index.isValid() or not index.column():
            return super().data(index,role)
        node = index.internalPointer()
        col = index.column()
        if role == Qt.UserRole:
            return node.id
        if role in (Qt.DisplayRole,Qt.ToolTipRole):
            if node.branch:
                row = self.branch_rows.get(node)
                if row is None:
                    return ""
                key = self.owner._columns[col].key
                if self.owner._aggregations.get(key) in ("count","distinct"):
                    return str(self.cell(node,col))
                return self.branches.display_text(row,col)
            row = self.positions.get(node)
            return self.values.display_text(row,col) if row is not None else ""
        return None


class _Append:
    @staticmethod
    def prepare(model, records, append):
        return records
