# HaeppyComplements 2.3.0 · Árboles en aplicaciones PySide6

Esta versión incorpora **HaeppyTree** y **HaeppyTreeGrid**. Si vienes de 2.2.1, puedes seguir usando `from haeppycomplements.powergrid import PowerGrid, ColumnDef`. No necesitas migrar tus tablas ni renombrar componentes.

| Necesito | Componente | Ejemplo |
|---|---|---|
| Filtrar, editar o exportar una tabla plana | [PowerGrid](powergrid_manual.md) | Liquidaciones por asesor |
| Recorrer una estructura, marcar hojas y mover ramas | [HaeppyTree](haeppytree_manual.md) | Perfiles y permisos |
| Combinar jerarquía, columnas, cálculos y filtros | [HaeppyTreeGrid](haeppytreegrid_manual.md) | Presupuesto por centro de costo |

## Instalar o actualizar

Después de la publicación en PyPI, ejecuta en el entorno virtual de tu aplicación:

```powershell
python -m pip install --upgrade "haeppycomplements[excel]==2.3.0"
python -c "import haeppycomplements as he; print(he.__version__, he.COMPONENTS)"
```

Sin exportación a Excel puedes instalar `haeppycomplements==2.3.0`. El paquete declara Python 3.9 o posterior y PySide6 6.5 o posterior. Usa una versión de PySide6 compatible con tu Python.

Para probar el paquete antes de publicarlo, desde el repositorio y con el wheel construido:

```powershell
python -m pip install --find-links ./dist "haeppycomplements[excel]==2.3.0"
```

## Primer árbol de permisos

Los identificadores deben ser únicos y estables. Marcar una rama afecta a todas sus hojas, incluso si una búsqueda oculta algunas. El estado intermedio indica que solo una parte está marcada.

```python
from PySide6.QtWidgets import QApplication
from haeppycomplements.haeppytree import HaeppyTree, TreeNode, SearchMode

app = QApplication.instance() or QApplication([])
tree = HaeppyTree(searchable=True, checkable=True, drag_drop=True)
tree.set_nodes([
    TreeNode("ventas", "Ventas", expanded=True, children=[
        TreeNode("norte", "Regional Norte", checked=True),
        TreeNode("sur", "Regional Sur"),
    ]),
    TreeNode("operaciones", "Operaciones", droppable=True),
])
tree.set_search_mode(SearchMode.FILTER_HIGHLIGHT)
tree.checkedNodesChanged.connect(print)
tree.search("Regional")
tree.resize(480, 360)
tree.show()
app.exec()
```

Puedes filtrar, resaltar o combinar ambas acciones. Personaliza las coincidencias con `HighlightStyle`. Limpia la búsqueda antes de mover nodos. Para recuperar las hojas marcadas usa `tree.get_checked_ids()`. La aplicación valida los permisos al guardar.

## Presupuesto con edición y consolidación

Ejecuta este ejemplo por separado. El saldo consolidado inicial de Operaciones es 800.000. Modifica una hoja para ver cómo cambia. El subtotal de la rama y el resumen de la tabla se calculan a partir de las hojas.

```python
from PySide6.QtWidgets import QApplication
from haeppycomplements.haeppytreegrid import (
    HaeppyTreeGrid, TreeNode, ColumnDef, ConditionalRule, ConditionalStyle,
)

app = QApplication.instance() or QApplication([])
grid = HaeppyTreeGrid(
    columns=[
        ColumnDef("centro", "Centro de costo", width=240),
        ColumnDef("saldo", "Saldo", type="number", format="#,##0",
                  width=170, editable=True, summary="sum"),
    ],
    nodes=[TreeNode("op", "Operaciones", expanded=True, children=[
        TreeNode("01", "Distribución", data={"saldo": 950000}),
        TreeNode("02", "Logística", data={"saldo": -150000}),
    ])],
    editable=True, track_changes=True,
)
grid.set_aggregation("saldo", "sum")
grid.add_rule(ConditionalRule(
    "Déficit", "saldo", "lt", 0,
    ConditionalStyle(foreground="#B62B43", background="#FFE6EA", bold=True),
))
grid.cellChanged.connect(lambda *args: print(grid.get_changes()))
grid.resize(680, 420)
grid.show()
app.exec()
```

En tu aplicación, utiliza los siguientes fragmentos desde botones o acciones mientras la ventana esté abierta. Reutiliza la instancia de `QApplication` existente.

### Guardar cambios y vistas

```python
import json
from dataclasses import asdict

vista = json.dumps(grid.save_state(), ensure_ascii=False)
ediciones = grid.get_changes()
traslados = [asdict(m) for m in grid.get_moves()]
grid.restore_state(json.loads(vista))
```

- **Ediciones.** Comprueba `grid.validate_all()` y consulta `grid.get_errors()`. Llama a `accept_changes()` después de guardar en tu sistema o a `revert_changes()` para descartar.
- **Movimientos.** Actívalos con `set_drag_drop(True)`. Usa `set_move_validator()` para aplicar reglas de negocio. Puedes deshacer el último traslado con `undo_move()` o confirmar el historial con `accept_moves()`. Con búsqueda, filtros u orden activos los movimientos se pausan.
- **Vistas.** La aplicación decide dónde almacenar el JSON y con qué usuario asociarlo. Una vista guarda preferencias, selección y expansión. Los datos y los cambios pendientes tienen un ciclo de persistencia independiente. Para recuperar solo las columnas usa `save_layout()` y `restore_layout()`.

### Presentación y Excel

La primera columna permanece fija por defecto. Para liberarla usa `grid.unfreeze_columns()`. Puedes agregar encabezados agrupados con `HeaderConfig`, barras con `ProgressStyle` y reglas de formato por celda, fila o subtotal.

```python
from haeppycomplements.haeppytreegrid import TreeExcelExportConfig

grid.exportFailed.connect(print)
grid.exportWarning.connect(print)
grid.export_excel("presupuesto.xlsx", open_file=False)
detalle = TreeExcelExportConfig(scope="leaves", include_path=True,
                                path_headers=("Área",))
contenido = grid.export_excel_bytes(config=detalle)
```

El alcance `tree` conserva ramas plegables, `visible` incluye las filas desplegadas y `leaves` genera detalle plano. Las fórmulas opcionales solo referencian hojas. En modo numérico, si faltan filas necesarias para una fórmula se conserva el valor calculado y se emite una advertencia.

### Trabajar con datos remotos

1. Declara las ramas vacías con `droppable=True`. Configura `TreeLazyConfig(enabled=True, block_size=100)`.
2. Proporciona una función que responda con `TreeLoadResult` o conecta `loadRequested` y entrega respuestas con `provide_data` o `provide_error`. Mantén un orden estable entre bloques.
3. Distingue el total cargado del total completo. Si el origen calcula totales, envíalos en `aggregates` y `metadata["totals"]` y selecciona `set_summary_scope("provider")`.
4. Para descargar todos los registros usa `TreeExcelExportConfig(data_source="provider")`. El proveedor debe responder a solicitudes con `purpose="export"`. Resuelve los cambios pendientes antes de exportar.

Consulta los [ejemplos completos de carga diferida](haeppytreegrid_manual.md#htg-06) para configurar caché, límites de memoria, filtros remotos, cancelación y reintentos.

## Demostraciones de la Gallery

La Gallery se ejecuta desde el repositorio. Instala las dependencias con `python -m pip install -e ".[excel]"`. Sustituye la opción en `python gallery/main.py --ht01`.

| Opción | Qué probar |
|---|---|
| `--ht01` | Buscar «Regional», cambiar el resaltado y marcar una rama |
| `--htg01` | Filtrar hojas y comparar los subtotales |
| `--htg02` | Editar porcentajes, validar y revertir |
| `--htg03` | Congelar columnas y cambiar los niveles de encabezado |
| `--htg04` | Guardar una vista, mover un centro y deshacer el traslado |
| `--htg05` | Exportar con una rama contraída y desplegarla en Excel |
| `--htg06` | Liberar una rama, recuperarla desde caché y simular un error |

Los controles de la Gallery son ejemplos de integración. No se agregan automáticamente a tu aplicación.
