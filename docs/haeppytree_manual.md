# HaeppyTree · HT-01

Ejecuta `python gallery/main.py --ht01` desde el repositorio. En la Gallery puedes alternar entre organización y permisos. El panel de información y los controles de estilo pertenecen a la demostración.

## Primer árbol

```python
from PySide6.QtWidgets import QApplication
from haeppycomplements.haeppytree import (
    HaeppyTree, TreeNode, TreeStyle, HighlightStyle, SearchMode,
)

app = QApplication([])
tree = HaeppyTree(checkable=True, searchable=True, drag_drop=True,
                  show_counts=True, style=TreeStyle(indent=24))
tree.set_nodes([
    TreeNode("COM", "Dirección comercial", expanded=True, children=[
        TreeNode("NOR", "Regional Norte", expanded=True, children=[
            TreeNode("a", "Ana López", checked=True),
            TreeNode("b", "Bruno Díaz"),
        ]),
        TreeNode("SUR", "Regional Sur", droppable=True),
    ]),
])
tree.checkedNodesChanged.connect(print)
tree.resize(550, 420)
tree.show()
app.exec()
```

Los siguientes ejemplos se insertan antes de `app.exec()`. Cada `id` debe ser una cadena única no vacía. Los nodos admiten `data` para información de negocio, `icon` de tipo QIcon y `tooltip`. Una carpeta vacía necesita `droppable=True`. Las raíces permanecen fijas. El arrastre viene desactivado por defecto.

## Consultar y modificar

Usa los métodos del componente para modificar los nodos. Las consultas devuelven referencias vivas, por lo que editar las listas de hijos directamente desincroniza el modelo.

```python
tree.add_node(TreeNode("c", "Clara"), "SUR", position=0)
tree.update_node("c", text="Clara Ruiz", data={"asesor": 32})
tree.select_node("c")
print([n.text for n in tree.get_path("c")])
print(tree.get_parent("c").id, tree.get_selected_node().id)
print(tree.get_nodes(), tree.get_children("SUR"), tree.get_node("c"))
tree.remove_node("c")
```

`get_node()` devuelve None para un ID ausente. `clear()` vacía el árbol. Usa `expand_all()`, `collapse_all()`, `expand_node(id)`, `collapse_node(id)` y `scroll_to_node(id)` para navegar.

## Casillas

Seleccionar una fila y marcarla son acciones independientes. Pulsa Espacio para marcar. Una rama parcial pasa a marcada. Las casillas de las ramas reflejan el estado de sus hojas, incluidas las ocultas por un filtro. Los contadores indican hojas marcadas sobre el total de hojas con casilla.

```python
tree.set_checked("NOR", True)
print(tree.get_checked_ids(), tree.get_checked_nodes())
tree.set_checked_ids(["b"])
print([node.id for node in tree.get_partial_nodes()])
```

Las consultas de marcados devuelven hojas. Puedes usar `check_all()`, `uncheck_all()` o `set_checkable(False)` para ocultar casillas sin perder las marcas. Cada nodo admite `enabled`, `checkable`, `draggable` y `droppable`.

## Búsqueda

```python
tree.set_search_mode(SearchMode.FILTER_HIGHLIGHT)
tree.set_highlight_style(HighlightStyle(
    background="#FFE58A", color="#342B00", bold=True,
    italic=False, underline=True,
))
tree.search("lopez")
print([n.id for n in tree.get_matches()])
tree.clear_search()
```

- `FILTER` muestra coincidencias, antecesores y contenido de las ramas coincidentes.
- `HIGHLIGHT` mantiene el árbol completo y resalta coincidencias.
- `FILTER_HIGHLIGHT` combina ambos y es el valor inicial.

La búsqueda por texto o identificador ignora mayúsculas y tildes. Al limpiar se recuperan expansión y selección. Para un buscador externo usa `tree.set_search_visible(False)` y conecta `buscador.textChanged.connect(tree.search)`.

Personaliza el árbol con `tree.set_tree_style(TreeStyle(row_height=40, font_size=16, accent="#007464"))`. Los campos `expand_icon` y `collapse_icon` reciben QIcon.

## Movimientos

Suelta en el centro de una carpeta para agregar al final o junto a un borde para reordenar. La posición es el índice final desde cero. Durante una búsqueda se bloquean los movimientos. El validador se ejecuta antes de modificar la jerarquía y debe devolver un booleano.

```python
def validar(nodo, destino, posicion):
    return not destino.data.get("bloqueado", False)

tree.set_drag_drop(True)
tree.set_move_validator(validar)
tree.moveRejected.connect(lambda nodo_id, destino_id, posicion, motivo: print(motivo))
tree.nodeMoved.connect(lambda n, origen, i, destino, j: print(n.id, destino.id, j))
ok = tree.move_node("b", "SUR", 0)
```

`move_node()` devuelve un booleano. Usa `set_move_validator(None)` para retirar la regla. La aplicación guarda los cambios de estructura y aplica los permisos de negocio.

## Estado y señales

```python
import json
texto = json.dumps(tree.save_state(), ensure_ascii=False)
# Después de volver a cargar la jerarquía con los mismos identificadores
tree.restore_state(json.loads(texto))
```

El estado versión 1 guarda `expanded`, `checked` y `selected`. Se ignoran los IDs ausentes. Durante la búsqueda se guarda la navegación previa y las marcas actuales. La aplicación almacena el JSON por usuario. La jerarquía, los movimientos, los estilos y los datos de negocio se conservan aparte.

| Señal | Argumentos |
|---|---|
| selectionChanged | Nodo actual o None |
| nodeClicked, nodeDoubleClicked | Nodo |
| nodeExpanded, nodeCollapsed | Nodo |
| checkStateChanged | Nodo, Qt.CheckState |
| checkedNodesChanged | Lista de identificadores de hojas |
| searchChanged | Texto, lista de nodos coincidentes |
| nodeMoved | Nodo, padre anterior, posición anterior, padre nuevo, posición nueva |
| moveRejected | ID de origen, ID de destino, posición, motivo |
