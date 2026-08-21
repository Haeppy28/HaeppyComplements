> **Manual del componente PowerGrid** (generado desde la documentacion original).
> Instalacion y uso de todo el proyecto: ver [README.md](../README.md).

# PowerGrid

Tabla avanzada con filtros, resumenes y edicion inline para PySide6.

## Instalacion

```bash
pip install PowerGrid
```

O desde el codigo fuente:
```bash
cd ExtendedQtableview
pip install -e .
```

## Uso basico

```python
from haeppycomplements.powergrid import setup_table, ColumnDef
from PySide6.QtWidgets import QApplication, QMainWindow

app = QApplication([])
window = QMainWindow()

grid = setup_table(
    columns=[
        ColumnDef("Codigo", type="text", width=100),
        ColumnDef("Fecha",  type="date", width=120, editable=True),
        ColumnDef("Total",  type="number", width=100, summary="sum"),
        ColumnDef("Estado", type="combo", width=120,
                  items=["Aprobado", "Anulado"]),
        ColumnDef("Sel",    type="checkbox", width=50),
    ],
    data=[["DOC-001", "15/01/2024", 1500.00, "Aprobado", True]],
    parent=window,
    filters=True,              # Habilita filtros
    filter_type="both",        # "boxes" | "menu" | "both" | "none"
    filter_visible=True,       # Toggle para mostrar/ocultar
    summaries=["sum", "count"],# Resumenes
    summary_style="""          # Estilo CSS personalizado
        SummaryBar {
            background-color: #e8f0fe;
            border-top: 2px solid #4a90d9;
        }
    """,
)

window.setCentralWidget(grid)
window.show()
app.exec()
```

## Parametros de setup_table

### Columnas
| Parametro | Tipo | Default | Descripcion |
|-----------|------|---------|-------------|
| columns | List[ColumnDef] | None | Definicion de columnas |
| headers | List[str] | None | Nombres (si no hay ColumnDef) |
| data | List[list] | None | Datos iniciales |

### Filtros
| Parametro | Tipo | Default | Descripcion |
|-----------|------|---------|-------------|
| filters | bool | True | Habilitar filtros |
| filters_position | str | "top" | "top" o "bottom" |
| filter_type | str | "both" | "boxes", "menu", "both", "none" |
| filter_visible | bool | True | Mostrar/ocultar cajas de filtro |
| filter_style | str | None | CSS personalizado para la fila de filtros |
| multi_filter_separator | str | ";" | Separador para criterios OR |

### Resumenes
| Parametro | Tipo | Default | Descripcion |
|-----------|------|---------|-------------|
| summaries | list | None | ["sum","count","avg","min","max"] |
| summaries_position | str | "bottom" | "top" o "bottom" |
| summary_style | str | None | CSS personalizado para la barra |

### Personalizacion
| Parametro | Tipo | Default | Descripcion |
|-----------|------|---------|-------------|
| colors | dict | None | header_bg, header_fg, selection_bg, etc. |
| row_height | int | 28 | Alto de fila |
| header_height | int | 32 | Alto de header |
| zebra | bool | True | Colores alternados |
| grid_lines | bool | True | Lineas de grid |

## Operadores de filtro disponibles en cajas

| Operador | Descripcion | Ejemplo |
|----------|-------------|---------|
| contains | Contiene el texto | "comision" |
| not contains | No contiene el texto | "!comision" |
| = | Igual a | "=1000" |
| != | Diferente de | "!=Anulado" |
| > | Mayor que | ">1000" |
| < | Menor que | "<500" |
| >= | Mayor o igual que | ">=1000" |
| <= | Menor o igual que | "<=500" |
| between | Entre dos valores | "1000,5000" |

Multiples criterios OR: usar ";" como separador (configurable).
Ejemplo en caja de texto: "comision; salario; factura"

## Metodos de la API

```python
grid.set_filter_visible(True/False)  # Mostrar/ocultar filtros
grid.toggle_filters()                # Alternar visibilidad
grid.is_filter_visible()             # Consultar estado
grid.clear_filters()                 # Limpiar todos los filtros
grid.add_row([...])                  # Agregar fila
grid.delete_selected_row()           # Eliminar fila seleccionada
grid.load_data(data)                 # Recargar datos
grid.get_data()                      # Obtener copia de datos
grid.get_visible_data()              # Solo datos visibles (filtrados)
grid.set_expandable(True)            # Activar sub-tablas por doble clic
grid.set_subtable_data(data, headers)# Establecer datos de sub-tablas

grid.set_expandable(True)            # Activar sub-tablas por doble clic
grid.set_subtable_data(data, headers)# Establecer datos de sub-tablas
```

## SubTablas con Lazy Loading (carga bajo demanda)

En entornos reales con muchos registros (ej. documentos de nomina con miles de
empleados), precargar todas las SubTablas con `set_subtable_data(data, headers)`
es costoso: habria que consultar todo aunque el usuario solo vea la tabla
principal. PowerGrid ofrece un modo lazy en el que **solo se consultan los
datos de la SubTabla cuando el usuario expande una fila**.

### 1. Marcar la columna clave con `is_key=True`

```python
HEADERS = [
    ColumnDef("Codigo", type="text", width=100, is_key=True),  # <-- clave del padre
    ColumnDef("Fecha",  type="date", width=90),
    ...
]
```

Al expandir una fila, PowerGrid devuelve el valor de la columna `is_key=True`
(el codigo del documento, por ejemplo). Si ninguna columna esta marcada, se
devuelve el indice de fila fuente.

### 2a. Modo asincrono (senal `subtableKeyRequested`)

```python
grid.set_expandable(True)
grid.set_subtable_data(None, SUB_HEADERS)   # solo encabezados, NO consulta nada
grid.subtableKeyRequested.connect(self._load_subtable)


def _load_subtable(self, key):
    rows = db.query("SELECT ... WHERE documento = ?", key)  # su consulta real
    self.grid.load_subtable_data(rows, key=key)              # respuesta a PowerGrid
```

### 2b. Modo sincrono (callback `set_subtable_loader`)

```python
grid.set_subtable_loader(self._load_subtable)


def _load_subtable(self, key):
    return db.query("SELECT ... WHERE documento = ?", key)   # devuelve las filas
```

El callback tambien puede devolver `None` (consulta asincrona) y responder
luego con `load_subtable_data(rows, key=key)`.

### SubTablas anidadas (varios niveles)

Cada SubTabla es un `PowerTableView` completo: puede tener su propio lazy
loading. Se obtiene con `sub_grid()` y se configura como el principal:

```python
emp_grid = grid.sub_grid()              # SubTabla de empleados
emp_grid.set_subtable_data(None, SUB_CONCEPTOS_HEADERS)
emp_grid.set_expandable(True)
emp_grid.set_subtable_loader(self._load_conceptos)  # clave = Codigo Empleado (is_key)
```

Ejemplo completo: `examples/demo_lazy_subtables.py` (20 documentos x 100
empleados x 4 conceptos, con contador de consultas).

## Titulo dinamico en las SubTablas

Cada SubTabla puede mostrar un titulo descriptivo en lugar del generico
"Detalle", combinando texto fijo y valores de la fila padre (la fila que se
esta expandiendo). Se configura con `set_subtable_title(template)` o con el
parametro `title=` de `set_subtable_data` / `set_subtable_config`.

### Placeholders (string)

```python
grid.set_subtable_data(None, SUB_EMPLEADOS_HEADERS,
                       title="Detalle de empleados documento - {KEY}")

emp_grid = grid.sub_grid()
emp_grid.set_subtable_data(None, SUB_CONCEPTOS_HEADERS,
                           title="Conceptos liquidados para el empleado {KEY} - {NOMBRE}")
```

- `{KEY}`: valor de la columna `is_key=True` de la fila padre (o el indice de
  fila si no hay columna marcada).
- `{NombreColumna}`: valor de cualquier columna de la fila padre, resolucion
  case-insensitive por `ColumnDef.name` o `ColumnDef.key`, con su formato de
  visualizacion (ej. numeros como `1,000.00`).
- Columna inexistente: se reemplaza por vacio.

### Callable

```python
grid.set_subtable_title(lambda row: f"Doc {row[0]} - {row[1]}")
```

El callable recibe la fila padre como lista de valores y debe devolver el texto.
Con `None` o `""` se restaura el titulo por defecto `"Detalle"`.

Ejemplo completo: `examples/demo_lazy_subtables.py`.

## Demo con base SQLite real (nomina)

Los archivos en `examples/example_db_sql/` permiten probar PowerGrid con
datos reales y consultas SQL: `nomina_db.XLSX` (428 documentos y 46.308
transacciones de nomina) se convierte en una base SQLite y el demo usa lazy
loading real.

### 1. Construir la base

```python
python examples/example_db_sql/build_db.py
```

Genera `nomina.db` con las tablas `documentos` y `transacciones` (con
indices en `doc_key` y `(doc_key, CEDULA)` para las consultas del lazy
loading). Requiere `openpyxl`.

### 2. Ejecutar el demo

```python
python examples/demo_nomina_db.py
```

Estructura (los 3 niveles se consultan bajo demanda con SQL real):
- Nivel 1: **documentos** (428) -> empleados por `doc_key`
- Nivel 2: **empleados** (hasta 241 por documento) -> conceptos por `doc_key + CEDULA`
- Nivel 3: **conceptos liquidados** del empleado

La barra de estado muestra el contador de consultas SQL: al iniciar solo se
consultan los 428 documentos; los empleados y conceptos se consultan únicamente
cuando se expande cada fila. Los titulos dinamicos muestran el contexto
(`doc_key`, `CEDULA`, `NOMBRE`) y las barras de resumen suman los valores.

## Popup del encabezado (clic derecho)

El clic derecho sobre cualquier encabezado abre un menu contextual con:

- **Ordenar**: Ascendente / Descendente / Quitar orden (tambien disponible
  programaticamente con `grid.sort_by_column(col, Qt.SortOrder)` o `None`).
- **Filtrar por {columna}**: filtro tipo Excel con buscador y botones
  **Seleccionar todo** (marca solo los valores visibles segun la busqueda),
  **Ninguno**, **Quitar filtro**, **Aplicar** y **Cancelar**. La caja de
  busqueda solo determina que valores se muestran; **Aplicar** confirma la
  seleccion y **Cancelar** la descarta. Los valores de cada columna muestran
  solo los disponibles tras los filtros de las demas columnas (como Excel).
  En columnas `type="date"` la lista se agrupa en **Año -> Mes -> Fecha** con
  seleccion jerarquica (marcar/desmarcar un año o mes propaga a sus fechas).
  En columnas checkbox o cuando `filter_type` no incluye menu, esta seccion se
  omite pero el resto del popup sigue disponible.
- **Copiar tabla al portapapeles**: copia encabezados + filas visibles como
  TSV (`grid.copy_table(only_visible=True/False)`); con filtros activos copia
  solo las filas visibles.
- **Mostrar/Ocultar fila de filtros**: alterna la visibilidad de la fila de
  filtros (check indicando el estado actual).
- **Exportar a Excel**: exporta la vista actual a `.xlsx` (ver seccion "Exportación a Excel").

## Iconos del menú del encabezado (parametrizables)

PowerGrid incluye iconos por defecto, pero el desarrollador puede
reemplazarlos por acción y por estado sin tocar la librería:

- **Por tabla** (se aplica a todos los popups):

  ```python
  grid.set_menu_icons({
      "asc":  {"normal": "sort_up.svg", "checked": "check.svg"},
      "copy": {"normal": ("clipboard.svg", "#3b82f6")},
  })
  
  # o directamente en setup_table:
  grid = setup_table(columns=..., data=..., menu_icons={...})
  ```

- **Por instancia del menú** (ajuste fino dentro del popup):

  ```python
  menu.act_asc.icons(normal="sort_up.svg", checked="check.svg")
  menu.act_copy.icons(normal=("clipboard.svg", "#3b82f6"))
  ```

### Especificación de un icono

| Valor | Significado |
|---|---|
| `"sort_up.svg"` | SVG de `haeppycomplements/powergrid/resources` con sus propios colores |
| `("sort_up.svg", "#ff0000")` | SVG tintado al color indicado |
| `r"C:/mis/iconos/flecha.svg"` | SVG propio (ruta absoluta) |
| `None` | Restaurar el default del nivel superior |

### Acciones y estados

Acciones: `asc`, `desc`, `clear`, `copy`, `filters`, `export`.
Estados: `normal`, `checked` (marcada/activa), `selected` (hover sin marcar),
`selected_checked` (hover + marcada), `disabled`.
Si no se define `selected_checked`, el hover sobre una opción marcada usa `selected`.
Si no se define `disabled`, Qt auto-grisa el icono normal como de costumbre.

Precedencia: **instancia del menú** > **tabla** > **default de PowerGrid**.

## Exportación a Excel

Exporta la **vista actual** de la tabla (solo columnas visibles y filas
que cumplen los filtros) a un archivo `.xlsx` con `openpyxl`, respetando
los tipos de `ColumnDef` (números reales, fechas, Verdadero/Falso) y el
estilo visual del `.qss` cargado (encabezados, zebra, fuentes, bordes,
anchos, alineación), con las líneas de cuadrícula apagadas.

```python
# Opción 1: ruta predefinida (guarda directo y abre Excel)
grid.export_excel(path="C:/Reportes/Nomina.xlsx")

# Opción 2: diálogo de guardado
grid.export_excel(save_dialog=True)   # o simplemente grid.export_excel()

# Sin abrir automáticamente el archivo
grid.export_excel(path="...", open_file=False)
```

También está disponible desde el **menú contextual del encabezado**
("Exportar a Excel..."). Requiere `openpyxl` (`pip install openpyxl`).

## Estilos default (presets)

PowerGrid incluye 5 hojas de estilo default y permite cargar una propia:

| Preset | Archivo | Identidad |
|---|---|---|
| `"modern_gray"` | `default_style.qss` | gris azulado medio (tokens) |
| `"modern_blue"` | `modern_blue.qss` | azul corporativo |
| `"modern_teal"` | `modern_teal.qss` | teal oscuro |
| `"dark_blue"` | `dark_blue.qss` | modo oscuro |
| `"violaceo_blue"` | `violaceo_blue.qss` | azul violáceo |

```python
# Seleccionar el preset al crear
grid = setup_table(columns=..., data=..., style_preset="modern_blue")

# Cambiar en caliente
grid.set_style_preset("dark_blue")

# Restaurar el preset actual (o el default si no hay preset)
grid.set_style(None)

# Cargar un .qss propio
grid.load_style_from_file("ruta/estilo.qss")

# O directamente una ruta como preset inicial
grid = setup_table(columns=..., data=..., style_preset="ruta/estilo.qss")
```

Los tres presets usan **tokens de color** (`__TOKEN__ = #hex` en el bloque
`TOKENS DE COLOR - VALORES DE MAQUINA` de la cabecera, sustituidos por
PowerGrid al cargar): editar los valores de la máquina retematiza toda la
hoja. Para crear un estilo propio basta copiar uno de los presets y cambiar
los valores de sus tokens.
