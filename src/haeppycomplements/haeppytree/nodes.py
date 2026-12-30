from dataclasses import dataclass, field
from typing import Any, List, Optional
from PySide6.QtCore import Qt


@dataclass(eq=False)
class TreeNode:
    id: str
    text: str
    children: List["TreeNode"] = field(default_factory=list)
    data: Any = field(default_factory=dict)
    icon: Any = None
    checked: bool = False
    expanded: bool = False
    enabled: bool = True
    checkable: bool = True
    draggable: bool = True
    droppable: Optional[bool] = None
    tooltip: str = ""
    total: int = field(default=0, init=False)
    marked: int = field(default=0, init=False)

    @property
    def branch(self):
        return bool(self.children or self.droppable)

    @property
    def state(self):
        if self.marked and self.marked < self.total:
            return Qt.PartiallyChecked
        return Qt.Checked if self.checked else Qt.Unchecked


def index_nodes(roots):
    nodes, parents, rows = {}, {}, {}
    stack = [(None, roots)]
    while stack:
        parent, siblings = stack.pop()
        for row, node in enumerate(siblings):
            if not isinstance(node, TreeNode) or not isinstance(node.id, str) or not node.id:
                raise ValueError("Se requiere un TreeNode con identificador de texto")
            if node.id in nodes:
                raise ValueError(f"Identificador duplicado o ciclo: {node.id}")
            if not isinstance(node.children, list) or not isinstance(node.text, str):
                raise TypeError("Se espera texto y una lista de hijos")
            nodes[node.id] = node
            parents[node] = parent
            rows[node] = row
        stack.extend((n, n.children) for n in reversed(siblings) if n.children)
    return nodes, parents, rows


def descendants(node):
    stack = [node]
    while stack:
        current = stack.pop()
        yield current
        stack.extend(reversed(current.children))
