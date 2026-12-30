# HaeppyTreeGrid

Ejecuta `python gallery/main.py --htg01` desde el repositorio. Selecciona **Centros de costo** o **Distribución contable**. Ambos ejemplos utilizan un modelo jerárquico compartido con el encabezado y la barra de resumen de PowerGrid.

## Primer ejemplo

```python
from PySide6.QtWidgets import QApplication
from haeppycomplements.haeppytreegrid import (
    HaeppyTreeGrid, TreeNode, ColumnDef, SearchMode, SummaryScope,
)

app = QApplication([])
grid = HaeppyTreeGrid(
    columns=[
        ColumnDef("centro", "Centro de costo", width=260),
        ColumnDef("codigo", "Código", width=120),
        ColumnDef("saldo", "Saldo", type="number", format="#,##0",
                  width=200, summary="sum"),
    ],
    tree_column="centro",
    filters=True, summary=True, searchable=True,
    checkable=False, sortable=True,
)
grid.set_aggregation("saldo", "sum")
grid.set_nodes([
    TreeNode("com", "Dirección comercial", expanded=True, children=[
        TreeNode("nor", "Regional Norte",
                 data={"codigo": "1010", "saldo": 64000000}),
        TreeNode("sur", "Regional Sur",
                 data={"codigo": "1020", "saldo": -12000000}),
    ]),
])
grid.resize(650, 380)
grid.show()
app.exec()
```

Inserta los ejemplos siguientes antes de `app.exec()`. Cada nodo requiere un ID de texto único. La columna jerárquica muestra `TreeNode.text`. Las otras columnas leen el diccionario `TreeNode.data` por clave. Una rama vacía puede declararse con `droppable=True`. Las raíces pueden ser varias.

## Filtrar, ordenar y buscar

```python
grid.set_filter("saldo", "lt", "0")
grid.set_filter("codigo", "starts", "10")
grid.sort_by("saldo", "asc")
print([n.text for n in grid.visible_nodes()])
print([n.id for n in grid.filtered_leaves()])
grid.clear_column_filter("codigo")
grid.clear_filters()
grid.sort_by("saldo", None)
```

- Un clic sobre el encabezado alterna orden ascendente, descendente y original. Se ordena cada conjunto de hermanos de manera independiente. La colección original conserva su orden.
- El botón del operador permite elegir cómo comparar. Se admiten los operadores de PowerGrid, entre ellos `contains`, `eq`, `ne`, `gt`, `ge`, `lt`, `le` y `between`. Consulta el operador y texto mediante `filter_of(clave)`.
- El clic derecho abre **Filtrar por valores**. Las condiciones de distintas columnas deben cumplirse simultáneamente en una misma hoja.
- `visible_nodes()` devuelve las filas accesibles según los filtros y la expansión, incluidas las que requieren desplazamiento. `filtered_leaves()` omite los padres e incluye hojas de ramas contraídas.
- El buscador general acepta el texto del nodo o su ID. Para otras claves de negocio utiliza el filtro de su columna. La búsqueda no distingue tildes ni mayúsculas.
- Al filtrar por una rama se consideran sus descendientes. Los filtros de las columnas siguen aplicándose a las hojas. La ruta de cada resultado se conserva.

```python
grid.set_search_mode(SearchMode.FILTER_HIGHLIGHT)
grid.search("regional")
grid.clear_search()
```

También se admiten `SearchMode.FILTER` y `SearchMode.HIGHLIGHT`. El segundo solo resalta. Para personalizar los colores usa `set_highlight_style(HighlightStyle(background="#ffedaa", color="#392700"))` e importa `HighlightStyle` desde el mismo módulo.

## Consolidación y resumen

Las ramas y la barra inferior se configuran por separado. Al omitir la operación de rama se conserva el dato original del padre. Los cálculos recorren las hojas una vez por rama y excluyen los subtotales intermedios. Contraer o marcar nodos no cambia los importes.

```python
grid.set_aggregation("saldo", "sum")
grid.set_summary("saldo", "min")
print(grid.aggregation_value("com", "saldo"))  # 52000000
print(grid.summary_value("saldo"))             # Texto formateado del mínimo
grid.set_filter("saldo", "lt", "0")
print(grid.aggregation_value("com", "saldo"))  # -12000000
grid.set_summary_scope(SummaryScope.ALL)
print(grid.aggregation_value("com", "saldo"))  # 52000000
grid.set_summary_scope(SummaryScope.FILTERED)
```

`FILTERED` es el alcance inicial. `ALL` mantiene las filas filtradas y calcula con todas las hojas. El menú azul cambia el alcance. Un clic en una celda del resumen permite elegir la operación. Están disponibles `sum`, `avg`, `min`, `max`, `count` y `distinct` según el tipo. Usa `None` para retirar una operación. Los valores de las ramas se calculan aparte sin escribir en `TreeNode.data`.

## Ajustar la vista

```python
grid.set_column_visible("codigo", False)
grid.move_column("saldo", 1)
grid.set_column_width("saldo", 230)
grid.set_filters_visible(True)
grid.set_summary_visible(True)
grid.reset_columns()
grid.set_checkable(True)
grid.set_checked("com", True)
grid.collapse_node("com")
grid.expand_all()
grid.copy_table()
```

La columna jerárquica conserva la primera posición y permanece habilitada en el selector. Las demás admiten cambio de posición, ancho y visibilidad. La copia incluye encabezados y filas expandidas en orden visual, con tabuladores y sangría. Al marcar una rama se incluyen hojas ocultas por filtros.

## Actualizar datos y recibir eventos

```python
grid.update_node("sur", data={"codigo": "1020", "saldo": -8000000})
grid.add_node(TreeNode("cen", "Regional Centro",
                       data={"codigo": "1030", "saldo": 1000000}), "com")
grid.select_node("cen")
print([n.text for n in grid.get_path("cen")])
grid.remove_node("cen")
grid.cellClicked.connect(lambda nodo, clave, valor: print(nodo.id, clave, valor))
grid.filtersChanged.connect(lambda: print(len(grid.filtered_leaves())))
```

Usa los métodos del componente para modificar la jerarquía. `update_node(..., data=...)` sustituye el diccionario completo. La aplicación atiende `reloadRequested` y entrega los registros mediante `set_nodes()`. La persistencia corresponde a la aplicación.

| Señal | Argumentos |
|---|---|
| selectionChanged | Nodo actual o None |
| nodeClicked, nodeDoubleClicked, nodeExpanded, nodeCollapsed | Nodo |
| cellClicked, cellDoubleClicked | Nodo, clave de columna, valor |
| checkedNodesChanged | Identificadores marcados |
| searchChanged | Texto y coincidencias |
| filtersChanged, reloadRequested | Sin argumentos |
| sortChanged | Clave, orden o None |
| summaryScopeChanged | SummaryScope |
| aggregationError | Nodo, clave y motivo |
| formattingError | Identificador, clave, operación y motivo |

## Comprobación en Gallery

En **Centros de costo**, elige el operador menor que en Saldo y escribe 0. La única hoja será Regional Sur. El resumen mostrará −12.000.000 en Total filtrado y 320.000.000 en Total general.

En **Distribución contable**, edita con doble clic el 20 % de Regional Norte y escribe 25. El exceso global será de $6.000.000. Cambia Regional Sur de 15 a 10 para equilibrar la distribución. Los porcentajes de la última columna expresan la participación en el grupo de origen. La base de nómina es de $120.000.000.

En HTG-01 el editor de porcentajes, el cálculo de participación, las barras de progreso y los colores condicionales son personalizaciones de la Gallery. Las etapas siguientes incorporarán edición general, formato condicional, congelación, vistas y movimientos, Excel y carga diferida.

## HTG-02 · Edición y agregaciones personalizadas

Ejecuta `python gallery/main.py --htg02`. La Gallery abre con dos cambios pendientes. Prueba subir Norte del 22 al 25 % y bajar Sur del 13 al 10 %. El botón Confirmar se habilita cuando el conjunto completo vuelve al 100 %. La demostración trabaja en memoria.

### Configuración

```python
from PySide6.QtWidgets import QApplication
from haeppycomplements.haeppytreegrid import HaeppyTreeGrid, ColumnDef, TreeNode

app = QApplication.instance() or QApplication([])
grid = HaeppyTreeGrid([
    ColumnDef("centro", "Centro de costo", width=250),
    ColumnDef("porcentaje", "Distribución", type="number",
              editable=True, minimum=0, maximum=100, required=True),
    ColumnDef("valor", "Valor asignado", type="number", summary="sum",
              format="#,##0", width=180),
], editable=True, track_changes=True)

grid.set_calculated_column(
    "valor", lambda nodo: 120_000_000 * round(nodo.data["porcentaje"] * 100) // 10_000,
    depends_on=["porcentaje"],
)
grid.set_aggregation("valor", "sum")
grid.set_nodes([TreeNode("com", "Comercial", expanded=True, children=[
    TreeNode("n", "Norte", data={"porcentaje": 60}),
    TreeNode("s", "Sur", data={"porcentaje": 40}),
])])

def validar_total(hojas):
    puntos = sum(round(n.data["porcentaje"] * 100) for n in hojas)
    return puntos == 10_000 or "La suma debe ser 100 %."

grid.set_global_validator(validar_total)
grid.resize(620, 360)
grid.show()
app.exec()
```

La edición y el seguimiento son opcionales y se activan por separado. Usa doble clic o F2 para editar, Intro para aplicar y Esc para cancelar la edición actual. Las ramas, las claves y los campos calculados son de solo lectura. `ColumnDef.editable_if` recibe el diccionario de valores interpretados de la fila. `set_editable(False)` permite desactivar la edición sin perder el lote.

### Validación

- La columna admite `required`, `minimum`, `maximum`, `max_length` y `validator(valor, fila)`. Un valor de celda rechazado conserva el dato previo. Corrige el intento o usa `revert_cell(id, clave)` para descartarlo y volver al original.
- `set_row_validator(funcion)` recibe una hoja. `set_branch_validator(funcion)` recibe la rama y todas sus hojas. `set_global_validator(funcion)` recibe todas las hojas, incluso las filtradas o contraídas. Pasa None para retirar la regla.
- Las reglas devuelven True o None si el dato es válido y False o un mensaje para indicar un error. Los errores de fila, rama y lote permiten seguir corrigiendo las celdas y bloquean la confirmación.
- `validate_all()` devuelve un booleano. Consulta `has_errors()`, `get_errors()` y `cell_error(id, clave)`. Los errores de rama o fila llevan columna None y los globales también llevan identificador None.

### Cambios y persistencia

Ejecuta estas instrucciones antes de `app.exec()` para probar el seguimiento.

```python
grid.set_cell_value("n", "porcentaje", 65)
assert grid.has_errors()
grid.set_cell_value("s", "porcentaje", 35)
assert grid.validate_all()
assert grid.original_value("n", "porcentaje") == 60
assert grid.current_value("n", "valor") == 78_000_000
for cambio in grid.get_changes():
    print(cambio.row_key, cambio.column, cambio.original_value, cambio.current_value)
```

`has_changes()`, `changed_nodes()`, `is_node_modified(id)` e `is_cell_modified(id, clave)` consultan el lote. Los cálculos derivados se actualizan sin sumar cambios manuales. Volver al valor inicial elimina la marca. Usa `revert_cell(id, clave)`, `revert_node(id)`, `revert_branch(id)` o `revert_changes()` para recuperar los originales.

Valida primero, guarda desde tu aplicación y llama a `accept_changes()` tras el guardado satisfactorio. Devuelve False si persisten errores. `set_nodes()` sustituye el lote, por lo que conviene consultar los cambios antes de recargar. Usa `set_cell_value()` para registrar ediciones por código. `update_node()` sigue siendo una operación estructural.

### Cálculos y funciones por rama

Las fórmulas reciben el nodo y actualizan su diccionario de datos. Declara las claves de entrada en `depends_on`. Las dependencias se ordenan antes de ejecutar las fórmulas y se rechazan los ciclos. Una excepción deja el resultado en None y genera un error. Para retirar la fórmula usa `set_calculated_column("valor", None)`.

```python
def dos_mayores(hojas):
    return sum(sorted((n.data["valor"] for n in hojas), reverse=True)[:2])

grid.set_aggregation("valor", dos_mayores)
grid.set_summary("valor", "sum")
```

La función recibe las hojas de la rama según el alcance del resumen. Puede recibir una lista vacía. El resumen conserva su propia operación. Las funciones deben evitar modificar los nodos.

### Señales de edición

| Señal | Argumentos |
|---|---|
| cellChanged | ID, clave, valor anterior y valor nuevo |
| nodeModified, branchModified | ID y estado de modificación |
| changesChanged | Cantidad de nodos y de celdas pendientes |
| changesAccepted, changesReverted | Lista de IDs |
| validationFailed | ID, clave, valor y mensaje |
| validationCleared | ID y clave |
| errorsChanged | Cantidad de errores |
| calculationError, aggregationError | Nodo, clave y mensaje |

La aplicación decide cómo visualizar las marcas, los errores y los controles de confirmación. Las barras de desplazamiento de HaeppyTreeGrid heredan los estilos de PowerGrid en ambos ejes.

## HTG-03 · Presupuesto por centro de costo

Ejecuta `python gallery/main.py --htg03`. Desplázate a la derecha para comparar la proyección con el presupuesto. Cambia el umbral, elige **Por fila** y prueba **Incluir ramas**. Los contadores y controles pertenecen a la Gallery.

### Ejemplo en una aplicación PySide6

Con una `QApplication` activa, crea el árbol y conserva una referencia a `grid`.

```python
from haeppycomplements.haeppytreegrid import (
    HaeppyTreeGrid, ColumnDef, TreeNode, ConditionalRule, ConditionalStyle,
    HeaderConfig, HeaderGroup, ProgressStyle,
)

grid = HaeppyTreeGrid(
    [ColumnDef("centro", "Centro", width=210),
     ColumnDef("ejecutado", "Ejecutado", type="number"),
     ColumnDef("avance", "Avance (%)", type="number", width=165)],
    nodes=[TreeNode("sur", "Sur", [
        TreeNode("01", "Andina", data={"ejecutado": 120, "avance": 110}),
        TreeNode("02", "Litoral", data={"ejecutado": 80, "avance": 75}),
    ], expanded=True)],
    header_config=HeaderConfig([
        HeaderGroup("cifras", "Ejecución", columns=["ejecutado", "avance"])
    ]),
)
grid.set_aggregation("ejecutado", "sum")
alerta = ConditionalStyle(foreground="#B62B43", background="#FFE6EA", bold=True)
grid.set_rules([
    ConditionalRule("Exceso", "avance", "gt", 100, alerta),
    ConditionalRule("Total alto", "ejecutado", "ge", 200, alerta, target="subtotal"),
])
grid.set_progress_style("avance", ProgressStyle())
grid.show()
```

### Reglas y barras

- `target="cell"` aplica el estilo a una celda de hoja. `"row"` afecta la fila de la hoja y `"subtotal"` evalúa la columna consolidada de cada rama. Una prioridad mayor prevalece por atributo. `stop_if_true=True` detiene la evaluación al coincidir.
- Usa `matched_rules("01", "avance")` para consultar las coincidencias. Puedes consultar con `get_rules` y `get_rule`, modificar con `add_rule`, `update_rule`, `remove_rule`, `enable_rule`, `disable_rule` y `clear_rules`, y solicitar repintado con `refresh_rules()`. Las señales son `rulesChanged`, `ruleEnabledChanged(nombre, activa)` y `ruleEvaluationError(nodo, nombre, mensaje)`.
- `ProgressStyle` usa un rango de 0 a 100. El 110 del ejemplo llena la barra y conserva el valor 110. Ajusta `minimum`, `maximum`, `color`, `background`, `show_value` y `use_conditional_color`. Para retirar la barra usa `grid.set_progress_style("avance", None)`.

### Columnas y encabezados

La columna jerárquica queda fija por defecto. La Gallery fija dos con `frozen_count=2`. Usa el menú contextual del título o `freeze_until("ejecutado")`. Consulta primero `can_freeze_until("ejecutado")` para comprobar si queda espacio. Usa `set_frozen_count(n)` para indicar la cantidad de columnas visibles desde la izquierda y `unfreeze_columns()` para liberar todas. Consulta `frozen_columns()`, `frozen_count()` e `is_column_frozen(clave)`. La señal `frozenColumnsChanged` entrega las claves en orden visual.

Anida grupos mediante `HeaderGroup(children=[...])`. Los títulos individuales cuentan como un nivel. Con `set_header_levels(1)` solo quedan esos títulos. Usa `set_header_groups_visible(False)` para ocultar las bandas conservando la configuración. Consulta `header_levels()`, `header_groups_visible()`, `header_path("avance")` y `get_header_group("cifras")`.

Cambia el diseño con `set_header_title`, `set_header_style` (recibe un `HeaderStyle`) y `set_header_level_height`. La configuración completa se gestiona con `get_header_config`, `set_header_config` y `clear_header_config`. Escucha `headerConfigChanged`, `headerLevelsChanged`, `headerGroupClicked`, `headerGroupDoubleClicked` y `headerGroupContextRequested`. Esta última entrega el grupo y la posición global del menú.

## HTG-04 · Vistas, persistencia y movimientos

Ejecuta `python gallery/main.py --htg04`. Mueve Regional Norte a Operaciones y aplica **Sobrecostos**. Vuelve a **Presupuesto general**. El centro sigue en Operaciones hasta que pulses **Deshacer**. La Gallery conserva las vistas en memoria durante la sesión. Escribe un nombre nuevo en **Mis vistas** para guardarla sin sobrescribir otra.

### Guardar y recuperar una vista

Cada nodo necesita un identificador estable. Las columnas se reconocen por su clave. La aplicación elige el nombre, el usuario y el almacenamiento. Por ejemplo, sobre una instancia `grid` ya configurada y con los nodos cargados:

```python
import json

vistas = {}
vistas["Cierre"] = json.dumps(grid.save_state(), ensure_ascii=False)
grid.stateRestoreWarning.connect(print)
estado = json.loads(vistas["Cierre"])
if grid.validate_state(estado):
    grid.restore_state(estado)
```

- `save_state()` devuelve un diccionario v2 con distribución, búsqueda, filtros de texto y valores, orden, niveles, resumen, expansión, selección y casillas. Las configuraciones de grupos, reglas, fórmulas y permisos siguen a cargo de la aplicación.
- `validate_state(estado)` comprueba la estructura sin aplicarla. `restore_state(estado)` lanza `ValueError` ante una estructura inválida y avisa con `stateRestoreWarning(str)` si faltan nodos o columnas. La lectura v1 de HaeppyTree recupera expansión, selección y casillas.
- `save_layout()` y `restore_layout(distribucion)` gestionan orden, visibilidad, anchos, ajuste automático y congelación sin tocar filtros ni navegación. `reset_state()` recupera la vista inicial del constructor. Si configuras las columnas o cargas nodos después, guarda tu propia vista base con `save_state()`.
- `stateChanged()` agrupa avisos en el ciclo de Qt. `stateRestored()` indica que la restauración terminó. Aplicar una vista conserva los traslados y ediciones pendientes.

### Trasladar centros y ramas

Los movimientos están desactivados inicialmente. Habilítalos con `drag_drop=True` en el constructor o mediante `set_drag_drop(True)`. En el ejemplo de la Gallery:

```python
grid.set_drag_drop(True)
grid.moveRejected.connect(lambda nodo, padre, posicion, motivo: print(motivo))
grid.set_move_validator(lambda nodo, destino, posicion: destino.id != "01")
if grid.can_move_node("1010", "20", 0):
    grid.move_node("1010", "20", 0)
```

La posición final empieza en cero. Omitirla agrega el nodo al final. Usa `move_up(id)` y `move_down(id)` para cambiar el orden entre hermanos. El validador recibe dos objetos TreeNode y la posición. Debe devolver un booleano y evitar efectos secundarios porque también se consulta al comprobar el permiso.

`movement_available()` informa si se puede mover en general. Una búsqueda, un filtro o un orden activo pausa tanto el arrastre como los movimientos por código y la reversión. Escucha `movementAvailabilityChanged(bool)` para actualizar botones. Al mover, `nodeMoved` entrega nodo, padre anterior, posición anterior, padre nuevo y posición nueva.

### Persistir o descartar movimientos

`get_moves()` entrega una copia cronológica de los registros inmutables `NodeMove`. Cada uno conserva `node_id`, `old_parent_id`, `old_position`, `new_parent_id` y `new_position`. Consulta `has_moves()` o `is_node_moved(id)`. Los registros se pueden convertir a diccionarios con `dataclasses.asdict`.

- Tras guardar los movimientos en la aplicación, llama a `accept_moves()` para limpiar el historial sin mover los nodos.
- `undo_move()` revierte el último traslado y `revert_moves()` revierte todos los pendientes. Devuelven `False` si no se pudo revertir. La reversión recupera la posición anterior sin ejecutar de nuevo el validador de negocio.
- `movesChanged(int)` entrega el número de movimientos pendientes. `movesAccepted(list)` y `movesReverted(list)` entregan los registros afectados.
- Las ediciones tienen su propio seguimiento. `accept_changes()` y `revert_changes()` afectan valores. Reemplazar el conjunto de datos con `set_nodes()` reinicia ambos historiales.

## HTG-05 · Exportación avanzada a Excel

Instala el extra opcional con `python -m pip install -e ".[excel]"` desde el repositorio. Ejecuta `python gallery/main.py --htg05` y abre **Opciones de Excel** en el menú azul. **Exportar a Excel** permite elegir un archivo y lo abre al terminar por defecto.

### Archivo o memoria

En los ejemplos, `grid` es una instancia de HaeppyTreeGrid con datos.

```python
from haeppycomplements.haeppytreegrid import TreeExcelExportConfig

grid.exportWarning.connect(print)
grid.exportFailed.connect(print)
grid.set_excel_config(TreeExcelExportConfig(sheet_name="Presupuesto"))
ruta = grid.export_excel("presupuesto.xlsx", open_file=False)
contenido = grid.export_excel_bytes()
```

`get_excel_config()` devuelve las opciones vigentes. El argumento `config=` de cada exportación permite reemplazarlas para una sola llamada. Sin ruta o con `save_dialog=True`, se muestra el selector de archivo. La exportación síncrona devuelve la ruta o los bytes y devuelve `None` si falla o se cierra el selector. La modalidad en memoria no abre Excel.

### Alcance y jerarquía

| scope | Contenido |
| --- | --- |
| `tree` | Árbol filtrado en orden visual. Las ramas contraídas conservan sus hijos ocultos y se pueden desplegar en Excel. |
| `visible` | Solo filas visibles, con sangría y sin descendientes ocultos. |
| `leaves` | Solo hojas filtradas, incluidas las que pertenecen a ramas contraídas. |

Con `preserve_expansion=False` el esquema se abre expandido. Excel admite siete niveles de agrupación. La exportación conserva la sangría adicional y emite una advertencia. La fila final usa el alcance de la barra de resumen aunque haya registros ocultos. Para omitirla usa `include_summary=False`.

```python
detalle = TreeExcelExportConfig(
    scope="leaves", include_path=True,
    path_headers=("Empresa", "Área"), open_file=False,
)
grid.export_excel("detalle.xlsx", config=detalle)
```

Los antecesores se agregan a la izquierda en columnas independientes. Los niveles sin título explícito reciben el nombre «Nivel N».

### Valores, fórmulas y diseño

- `value_mode="typed"` conserva tipos numéricos y fechas. `"display"` entrega texto de presentación y `"raw"` conserva los valores de origen. La demo traduce los importes a formato monetario y el avance de 80 a 0,8 con formato porcentual. Los textos que empiezan por `=` permanecen como texto.
- `include_formulas=True` habilita SUM, AVERAGE, MIN, MAX y COUNTA compatibles en modo typed. Solo se referencian hojas para evitar sumar consolidaciones dos veces. Las fórmulas requieren recálculo en Excel. Los cálculos personalizados, operaciones incompatibles y totales que necesitan hojas ausentes conservan su valor y generan `exportWarning`. Las columnas calculadas por Python se exportan como valores.
- `include_multilevel_headers`, `include_conditional_formatting`, `include_progress_bars`, `freeze_headers`, `freeze_columns` y `use_theme` están activos inicialmente. Los colores condicionales se capturan al exportar. Las barras de datos son nativas de Excel.

### Trabajo en segundo plano

```python
grid.exportStarted.connect(lambda ruta: print("Inicio", ruta))
grid.exportProgress.connect(lambda hechos, total: print(hechos, total))
grid.exportFinished.connect(print)
grid.exportCancelled.connect(lambda: print("Cancelado"))
grid.export_excel_async("informe.xlsx", open_file=False)
```

La captura de datos, callbacks y estilos se realiza en el hilo de interfaz antes de lanzar el trabajo. El libro se genera en segundo plano a partir de esa captura. El parámetro `block_size` controla el intervalo de notificación de filas, con 1000 por defecto. El libro se construye en memoria. Para obtener bytes en segundo plano conecta `exportBytesReady` y usa `export_excel_async(as_bytes=True)`.

Solo se admite una exportación simultánea por tabla. `cancel_excel_export()` solicita la cancelación. El proceso comprueba la solicitud entre filas y antes de sustituir el destino. Si ya está comprimiendo el libro, la cancelación puede tardar hasta que termine esa operación. Un fallo al abrir un libro ya guardado genera una advertencia.

<a id="htg-06"></a>
## HTG-06 · Carga diferida y optimización

Ejecuta `python gallery/main.py --htg06`. La demo empieza con cinco centros de Dirección comercial y simula 100.000 centros disponibles. El selector cambia la cantidad de hijos por solicitud. Activa **Caché**, abre Operaciones, pulsa **Liberar rama** y vuelve a abrirla. El contador de aciertos aumenta sin otra consulta. Activa **Simular error** y pulsa **Cargar más** para probar **Reintentar**.

### Proveedor por función

Con una QApplication activa puedes ejecutar el ejemplo siguiente. La aplicación mantiene los permisos y el acceso al origen. El proveedor se ejecuta fuera del hilo gráfico. Evita acceder a widgets o compartir conexiones que no sean seguras entre hilos.

```python
from haeppycomplements.haeppytreegrid import (
    HaeppyTreeGrid, TreeNode, ColumnDef, TreeLazyConfig, TreeLoadResult,
    TreeCacheConfig, TreeMemoryConfig, TreeExcelExportConfig,
)

def consultar(r):
    total = 20_000
    fin = min(r.offset + r.limit, total)
    hijos = [
        TreeNode(f"{r.parent_id}-{i}", f"Centro {i}", data={"valor": i + 1})
        for i in range(r.offset, fin)
    ]
    return TreeLoadResult(
        nodes=hijos, total=total,
        aggregates={"valor": total * (total + 1) // 2},
        metadata={"totals": {"valor": total * (total + 1) // 2}},
    )

config = TreeLazyConfig(
    enabled=True, block_size=100, auto_load=True,
    cache=TreeCacheConfig(enabled=True, max_blocks=8, ttl_seconds=300),
    memory=TreeMemoryConfig(max_loaded_nodes=5000),
)
grid = HaeppyTreeGrid(
    [ColumnDef("name", "Centro"), ColumnDef("valor", "Valor", type="number", summary="sum")],
    nodes=[TreeNode("10", "Operaciones", droppable=True)],
    lazy_config=config, data_provider=consultar,
)
grid.set_aggregation("valor", "sum")
grid.loadFailed.connect(lambda req, error: print(req.parent_id, error))
grid.show()
grid.expand_node("10")
```

Para usar el modo local omite tanto el proveedor como la configuración. Una rama vacía que admite hijos debe declarar `droppable=True`. Si el proveedor suministra también las raíces, comienza con `nodes=[]` y llama a `grid.load_children(None)`. Usa identificadores de texto únicos en todo el árbol. Para la paginación garantiza un orden estable, con un criterio de desempate único.

### Proveedor mediante señales

Como alternativa a la función, conecta `loadRequested` antes de expandir la primera rama. El ejemplo usa un temporizador para simular la respuesta de un servicio. En producción conecta la finalización de la tarea externa a `provide_data` o `provide_error`.

```python
from PySide6.QtCore import QTimer

arbol = HaeppyTreeGrid(
    [ColumnDef("name", "Centro"), ColumnDef("valor", "Valor", type="number")],
    nodes=[TreeNode("10", "Operaciones", droppable=True)],
    lazy_config=TreeLazyConfig(enabled=True),
)

def solicitar(req):
    def entregar():
        if arbol.request_cancelled(req.request_id):
            return
        try:
            arbol.provide_data(req.request_id, consultar(req))
        except Exception as error:
            arbol.provide_error(req.request_id, str(error))
    QTimer.singleShot(100, entregar)

arbol.loadRequested.connect(solicitar)
arbol.show()
arbol.expand_node("10")
```

`set_data_provider(funcion)` registra un proveedor y `set_data_provider(None)` permite responder por señales. `loadStarted` anuncia solicitudes. `loadRequested` pide respuestas cuando se utiliza el modo de señales. `request_cancelled(id)` también devuelve verdadero para solicitudes ya finalizadas.

### Contrato de datos

- `TreeLoadRequest` incluye `request_id`, `parent_id`, `offset` desde cero, `limit`, `search`, `filters`, `sort`, `generation` y `purpose` (load o export).
- `TreeLoadResult` acepta `nodes`, `total` de hijos directos, `has_more`, `aggregates` por columna y `metadata`. Si se desconoce el total, indica `has_more` o devuelve un último bloque corto. Una respuesta vacía debe terminar la paginación. No repitas identificadores ni devuelvas más hijos que el límite.
- Para activar operaciones remotas usa `remote_search`, `remote_filters` y `remote_sort`. Implementa esas condiciones en el origen antes de paginar. Cada filtro contiene `operator`, `text` y `values`. El orden es una pareja de clave y dirección. Devuelve las rutas de coincidencias como TreeNode anidados bajo la rama solicitada, con una entrada por hijo directo. Las consultas se reinician por raíz. Las respuestas de generaciones anteriores se descartan.
- `metadata["choices"]` admite un diccionario de claves y listas de valores para los desplegables de filtros remotos. `aggregates` alimenta el subtotal de la rama y `metadata["totals"]` el resumen global. Usa `grid.set_summary_scope("provider")` para verlos. Un total ausente se muestra sin valor. `"filtered"` y `"all"` trabajan con registros cargados. `SummaryScope.LOADED` es un alias de ALL.
- La función de ejemplo genera datos sin filtros. Una consulta real debe respetar el alcance solicitado. La Gallery mantiene la búsqueda y los filtros de pantalla en modo local.

### Ciclo de carga y memoria

`get_lazy_config()` y `set_lazy_config(config)` permiten consultar y sustituir la configuración. Las opciones son inmutables. Usa `dataclasses.replace` para modificar una copia.

| Operación | API |
|---|---|
| Solicitar hijos o el siguiente bloque | `load_children(id)`, `load_more(id)` |
| Sustituir por un primer bloque actualizado | `reload_branch(id)` |
| Cancelar o reintentar | `cancel_load(id)`, `cancel_all_loads()`, `retry_load(id)` |
| Estado | `branch_info(id)`, `has_more(id)`, `is_loading(id)`, `loading_branches()` |
| Uso | `loaded_count()`, `memory_info()`, `cache_info()` |
| Liberación | `release_branch(id)`, `release_unused()`, `invalidate_branch(id)`, `clear_cache()` |

Cada rama comunica UNLOADED, LOADING, PARTIAL, LOADED, ERROR o CANCELLED. Los métodos de carga devuelven el identificador solicitado o False si no se inició. `loadProgress(parent_id, cargados, total)` admite total desconocido. Los resultados se comunican por `loadFinished(solicitud, resultado)`, `loadFailed(solicitud, mensaje)`, `loadCancelled(solicitud)` y `branchStateChanged(id, estado)`.

Por defecto se admiten cuatro solicitudes simultáneas y 30 segundos de espera. La cancelación descarta la respuesta y no termina por fuerza una consulta ya iniciada. Configura un tiempo de espera en tu servicio. `cancel_on_collapse` está activo y `release_on_collapse` está desactivado. `auto_load` se activa explícitamente. `prefetch_threshold` indica la distancia al final del bloque.

La caché es opcional y está separada de las filas incorporadas. Liberar una rama no invalida sus bloques en caché. `max_loaded_nodes` limita hojas cargadas y `max_memory_mb` se basa en una estimación de datos y caché Python, no en el consumo total de Qt o del proceso. Se priorizan ramas contraídas y menos utilizadas y se retiran bloques desde el final para conservar la paginación. Si los datos protegidos impiden liberar memoria se emite `memoryLimitReached`. Los demás eventos son `cacheChanged`, `branchReleased`, `releaseBlocked` y `providerTotalsChanged`.

Mantén `protect_changes=True` para proteger ediciones y validaciones pendientes. No desactives esta protección si necesitas recuperar cambios locales. Los movimientos requieren ramas completas y su historial protege los nodos necesarios para revertirlos. Las vistas guardan las cantidades cargadas de ramas expandidas para recuperarlas progresivamente. Escucha las señales de carga para conocer la finalización de cada consulta.

### Exportación completa

```python
opciones = TreeExcelExportConfig(data_source="provider", scope="tree", open_file=False)
grid.export_excel_async("centros.xlsx", config=opciones)
```

El valor predeterminado de `data_source` es `"loaded"`. Con `"provider"` se recorren bloques independientes del árbol visual. El proveedor debe reconocer `purpose="export"`, respetar búsqueda, filtros y orden, y entregar valores calculados y agregaciones personalizadas cuando corresponda. Usa números para las columnas numéricas y datos escalares serializables. El exportador emplea almacenamiento temporal SQLite, escritura progresiva y el libro comprimido en memoria. Las fórmulas pueden requerir índices adicionales. Se conservan los límites de Excel. Resuelve cambios, movimientos y errores antes de solicitar la exportación remota.
