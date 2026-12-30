from PySide6.QtCore import Qt, Signal, QSignalBlocker
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLineEdit
from .nodes import descendants, index_nodes
from .checks import recalculate, cascade
from .styles import TreeStyle, HighlightStyle
from .model import TreeModel
from .search import TreeSearch, SearchMode, fold
from .delegate import TreeView
from .icons import glyph
from .drag_drop import TreeDragDrop
from .state import snapshot, validate


class HaeppyTree(QWidget, TreeDragDrop):
    model_type = TreeModel
    view_type = TreeView
    selectionChanged = Signal(object)
    checkStateChanged = Signal(object, object)
    checkedNodesChanged = Signal(list)
    nodeClicked = Signal(object)
    nodeDoubleClicked = Signal(object)
    nodeExpanded = Signal(object)
    nodeCollapsed = Signal(object)
    nodeMoved = Signal(object, object, int, object, int)
    moveRejected = Signal(str, str, object, str)
    searchChanged = Signal(str, list)

    def __init__(self, parent=None, *, checkable=True, drag_drop=False,
                 searchable=True, show_counts=True, style=None):
        super().__init__(parent)
        self.checks = checkable
        self.movable = drag_drop
        self.show_counts = show_counts
        self.theme = style or TreeStyle()
        self.highlight = HighlightStyle()
        self.mode = SearchMode.FILTER_HIGHLIGHT
        self.query = ""
        self.matches = []
        self.engine = TreeSearch()
        self.model = self.model_type(self)
        self.view = self.view_type(self)
        self.view.setModel(self.model)
        self.view.setDragEnabled(drag_drop)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        self.input = QLineEdit(placeholderText="Buscar por nombre o código…")
        self.input.addAction(glyph("search"), QLineEdit.LeadingPosition)
        self.input.setClearButtonEnabled(True)
        self.input.setStyleSheet("QLineEdit{border:1px solid #cdd9e8;border-radius:6px;padding:8px;color:#193453;} QLineEdit:focus{border-color:#2563eb;}")
        layout.addWidget(self.input)
        layout.addWidget(self.view, 1)
        self.set_search_visible(searchable)
        self.input.textChanged.connect(self.search)
        self.view.selectionModel().currentChanged.connect(self._current)
        self.view.clicked.connect(lambda i: self.nodeClicked.emit(i.internalPointer()))
        self.view.doubleClicked.connect(lambda i: self.nodeDoubleClicked.emit(i.internalPointer()))
        self.view.expanded.connect(lambda i: self._expand(i, True))
        self.view.collapsed.connect(lambda i: self._expand(i, False))

    def _expand(self, index, value):
        node = index.internalPointer()
        if node:
            node.expanded = value
            (self.nodeExpanded if value else self.nodeCollapsed).emit(node)

    def _current(self, index, previous):
        self.selectionChanged.emit(index.internalPointer())

    def set_nodes(self, nodes):
        roots = list(nodes)
        index_nodes(roots)
        self.clear_search()
        for root in roots:
            for node in descendants(root):
                if node.children and node.checked:
                    cascade(node, True)
        self.model.load(roots)
        self._expand_ids([n.id for n in self.model.nodes.values() if n.expanded])

    def _reload(self):
        state = snapshot(self)
        text = self.input.text()
        self.clear_search()
        self.model.load(self.model.roots)
        self._expand_ids(state["expanded"])
        if self.get_node(state["selected"]):
            self.view.setCurrentIndex(self.model.at(self.get_node(state["selected"])))
        if text:
            self.search(text)

    def get_nodes(self):
        return list(self.model.roots)

    def get_node(self, id):
        return self.model.nodes.get(id)

    def get_parent(self, id):
        return self.model.parents[self.model.nodes[id]]

    def get_children(self, id):
        return list(self.model.nodes[id].children)

    def get_path(self, id):
        result = []
        node = self.model.nodes[id]
        while node:
            result.append(node)
            node = self.model.parents[node]
        return result[::-1]

    def add_node(self, node, parent_id=None, position=None):
        if self.model.nodes.keys() & index_nodes([node])[0].keys():
            raise ValueError("Identificador duplicado")
        siblings = self.model.roots if parent_id is None else self.model.nodes[parent_id].children
        if node.checked and node.children:
            cascade(node, True)
        siblings.insert(len(siblings) if position is None else position, node)
        self._reload()

    def update_node(self, id, **changes):
        node = self.model.nodes[id]
        if changes.keys() - {"text","data","icon","enabled","checkable","draggable","droppable","tooltip","checked","expanded"}:
            raise ValueError("Propiedad no actualizable")
        if "text" in changes and not isinstance(changes["text"], str):
            raise TypeError("Texto no válido")
        checked = changes.pop("checked", None)
        for attr, value in changes.items():
            setattr(node, attr, value)
        if checked is not None:
            self.set_checked(id, checked)
        self._reload()

    def remove_node(self, id):
        node = self.model.nodes[id]
        parent = self.get_parent(id)
        (parent.children if parent else self.model.roots).remove(node)
        self._reload()
        return node

    def clear(self):
        self.set_nodes([])

    def select_node(self, id):
        for ancestor in self.get_path(id)[:-1]:
            self.expand_node(ancestor.id)
        self.view.setCurrentIndex(self.model.at(self.model.nodes[id]))

    def get_selected_node(self):
        return self.view.currentIndex().internalPointer()

    def get_checked_nodes(self):
        return [n for n in self.model.nodes.values() if not n.branch and n.checkable and n.checked]

    def get_checked_ids(self):
        return [n.id for n in self.get_checked_nodes()]

    def get_partial_nodes(self):
        return [n for n in self.model.nodes.values() if n.state == Qt.PartiallyChecked]

    def _change(self, action):
        nodes = list(self.model.nodes.values())
        before = {n:n.state for n in nodes}
        action()
        recalculate(nodes)
        changed = [(n,n.state) for n in nodes if before[n] != n.state]
        self.view.viewport().update()
        for n, state in changed:
            index = self.model.at(n)
            self.model.dataChanged.emit(index,index,[Qt.CheckStateRole])
            self.checkStateChanged.emit(n,state)
        if changed:
            self.checkedNodesChanged.emit(self.get_checked_ids())

    def set_checked(self, id, state):
        self._change(lambda: cascade(self.model.nodes[id], state == Qt.Checked or state is True))

    def set_checked_ids(self, ids):
        keys = set(ids)
        def apply():
            for n in self.model.nodes.values():
                if n.enabled and n.checkable and not n.branch:
                    n.checked = n.id in keys
        self._change(apply)

    def check_all(self):
        self._set_all(True)

    def uncheck_all(self):
        self._set_all(False)

    def _set_all(self, value):
        def apply():
            for root in self.model.roots:
                cascade(root, value)
        self._change(apply)

    def expand_node(self, id):
        self.view.expand(self.model.at(self.model.nodes[id]))

    def collapse_node(self, id):
        self.view.collapse(self.model.at(self.model.nodes[id]))

    def expand_all(self):
        self.view.expandAll()

    def collapse_all(self):
        self.view.collapseAll()

    def scroll_to_node(self, id):
        self.view.scrollTo(self.model.at(self.model.nodes[id]))

    def _expand_ids(self, ids):
        keys = set(ids)
        for n in self.model.nodes.values():
            if n.branch:
                n.expanded = n.id in keys
                self.view.setExpanded(self.model.at(n), n.expanded)

    def set_checkable(self, enabled):
        self.checks = bool(enabled)
        self.view.viewport().update()

    def set_drag_drop(self, enabled):
        self.movable = bool(enabled)
        self.view.setDragEnabled(self.movable and not self.query)

    def set_search_visible(self, visible):
        self.input.setVisible(visible)

    def set_search_mode(self, mode):
        mode = SearchMode(mode)
        if self.mode == mode:
            return
        self.mode = mode
        if self.query:
            self.search(self.input.text())

    def set_highlight_style(self, style):
        self.highlight = style
        self.view.viewport().update()

    def set_tree_style(self, style):
        self.theme = style
        self.view.apply_style()

    def get_matches(self):
        return list(self.matches)

    def search(self, text):
        query = fold(text.strip())
        with QSignalBlocker(self.input):
            self.input.setText(text)
        if not query and not self.query:
            return []
        if query and not self.query:
            self.before = ([n.id for n in self.model.nodes.values() if n.expanded], self.get_selected_node())
        self.query = query
        self.view.setDragEnabled(self.movable and not query)
        self.matches, visible = self.engine.find(self.model, query) if query else ([], set())
        filtering = bool(query and self.mode != SearchMode.HIGHLIGHT)
        for node in self.model.nodes.values():
            self.view.setRowHidden(self.model.rows[node], self.model.at(self.model.parents[node]),
                                   filtering and node not in visible)
        if query:
            self._expand_ids([n.id for n in self.model.nodes.values() if not filtering or n in visible])
            selected = self.matches[0] if self.matches else None
        else:
            expanded, selected = self.before
            self.before = None
        self.view.setCurrentIndex(self.model.at(selected))
        if not query:
            self._expand_ids(expanded)
        if query:
            self.view.scrollToTop()
        self.view.viewport().update()
        self.searchChanged.emit(text, self.get_matches())
        return self.get_matches()

    def clear_search(self):
        self.search("")

    def save_state(self):
        return snapshot(self)

    def restore_state(self, state):
        validate(state)
        self.clear_search()
        self.set_checked_ids(state["checked"])
        self.view.setCurrentIndex(self.model.at(self.get_node(state.get("selected"))))
        self._expand_ids(state["expanded"])
