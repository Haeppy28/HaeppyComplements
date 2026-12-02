> **Manual del componente PowerGrid 2.0.**
> Instalacion y uso de todo el proyecto: ver [README.md](../README.md).

# PowerGrid

Tabla avanzada para PySide6: filtros en el encabezado, resumenes alineados,
columnas movibles, subtablas con carga bajo demanda, exportacion a Excel y
temas claro/oscuro por tokens de color.

## Instalacion

```bash
pip install haeppycomplements
pip install "haeppycomplements[excel]"   # + exportar a Excel (openpyxl)
```

## Uso basico

```python
from PySide6.QtWidgets import QApplication
from haeppycomplements.powergrid import PowerGrid, ColumnDef

app = QApplication([])

columns = [
    ColumnDef("nombre", "Nombre", width=180, is_key=True),
    ColumnDef("ingreso", "Ingreso", type="date", width=110, format="dd/MM/yyyy"),
    ColumnDef("salario", "Salario", type="number", width=120, format="$#,##0.00",
              summary="sum"),
    ColumnDef("estado", "Estado", type="badge", width=110,
              badges={"Activo": "success", "Inactivo": "muted"}),
]
rows = [["Ana Gomez", "15/01/2024", 4500000, "Activo"],
        ["Luis Perez", "02/03/2025", 3200000, "Inactivo"]]

grid = PowerGrid(columns, rows, summary=True)
grid.resize(900, 400)
grid.show()
app.exec()
```

## Constructor de PowerGrid

`PowerGrid(columns, rows=None, parent=None, *, filters=True, summary=False,
sortable=True, editable=False, zebra=True, row_height=30, debounce_ms=250,
style="light", tokens=None, context_menu=True)`

| Parametro | Descripcion |
|---|---|
| `columns` | Lista de `ColumnDef` (claves unicas) |
| `rows` | Listas, dicts (por clave) u objetos (atributo = clave) |
| `filters` | Muestra la fila de filtros del encabezado al inicio |
| `summary` | Habilita la barra de resumen |
| `sortable` | Orden al hacer clic en el titulo |
| `editable` | Edicion en linea de las columnas con `editable=True` |
| `zebra` | Filas alternadas |
| `row_height` | Alto de fila en px |
| `debounce_ms` | Espera tras escribir en un filtro antes de aplicarlo |
| `style` | Tema: `"light"` o `"dark"` |
| `tokens` | Diccionario de tokens que sobreescribe el tema |
| `context_menu` | Menu contextual de las filas (copiar fila) |

### ColumnDef

`ColumnDef(key, title=None, type="text", width=100, min_width=40, stretch=False,
visible=True, hideable=True, is_key=False, format=None, alignment=None, empty_text="",
summary=None, filter=True, filter_operator=None, badges=None, items=None,
editable=False, foreground=None, background=None, checkable=True)`

- **type**: `text`, `number`, `date`, `datetime`, `badge`, `checkbox`, `combo`.
- **format**: numeros `"#,##0.00"`, `"$#,##0.00"`, `"0"`; fechas con tokens
  `dd/MM/yyyy`, `dd/MM/yyyy hh:mm`, etc. Salida `es_CO` (miles `.`, decimales `,`,
  redondeo half-up).
- **summary**: `count`, `distinct`, `sum`, `avg`, `min`, `max` (segun el tipo).
- **filter_operator**: operador inicial (`contains` para texto, `ge` para
  numeros y fechas). Los codigos de 1.x (`">="`, `"="`) siguen aceptandose.
- **badges**: `{valor: rol}` con roles `success`, `warning`, `danger`, `info`,
  `muted`, `accent`.
- **foreground / background**: color fijo o `callable(values) -> color`.
- **hideable=False**: la columna no se puede ocultar (panel "Columnas").
- **empty_text**: texto que se muestra en las celdas vacías (por ejemplo "Nunca"); los filtros, el orden y el resumen las siguen tratando como vacías.
- **checkable=False**: checkbox de solo lectura.

## Filtros

Cada columna tiene una caja en el encabezado con un boton de operador. Operadores:

| Codigo | Significado |
|---|---|
| `contains`, `not_contains` | Contiene / no contiene |
| `starts`, `ends`, `not_starts`, `not_ends` | Empieza / termina (o no) |
| `eq`, `ne` | Igual / distinto |
| `gt`, `ge`, `lt`, `le` | Mayor, mayor o igual, menor, menor o igual |
| `between` | Entre dos valores: `2026; 2027` |

- La comparacion ignora mayusculas y acentos.
- **Varios valores** con `;`: los operadores positivos aceptan que *cualquiera*
  coincida; los negativos exigen que *ninguno* coincida. `between` necesita
  exactamente 2 valores; con otra cantidad el filtro queda inactivo y la caja se
  marca como invalida.
- En columnas numericas y de fecha la comparacion es tipada; en fechas se
  aceptan periodos parciales (`2026`, `03/2026`).
- El menu de la columna (clic derecho en el titulo) abre el filtro por valores
  (lista con busqueda; arbol Ano -> Mes -> Fecha para fechas).

```python
grid.set_filter("salario", "ge", "3000000")
grid.filter_of("salario")        # ("ge", "3000000")
grid.clear_filters()
grid.set_filters_visible(False)
```

## Resumenes

Con `summary=True` la barra inferior muestra el resultado bajo cada columna (solo
sobre filas filtradas). Clic en una celda para elegir otra operacion.

```python
grid.set_summary("salario", "avg")
grid.summary_value("salario")    # texto formateado
grid.set_summary_visible(False)
```

## Columnas y vista

Arrastrar un titulo reordena; el boton de opciones (esquina del encabezado)
abre el panel **Columnas** para mostrar/ocultar.

```python
grid.set_column_visible("correo", False)
grid.move_column("salario", 0)
grid.set_column_width("nombre", 220)
grid.sort_by("salario", "desc")          # sort_by("", None) quita el orden
state = grid.save_state()                # dict JSON-serializable
grid.restore_state(state)                # tolerante: nunca lanza
grid.stateChanged.connect(lambda s: ...) # al mover, ocultar, ordenar, redimensionar
```

El estado no guarda los valores de los filtros.

## Datos y senales

```python
grid.set_rows(rows)       # reemplaza filas (mantiene filtros y orden)
grid.add_row(row)
grid.remove_row(source_row)
grid.rows()               # objetos originales
grid.visible_rows()       # filtradas y en el orden mostrado
grid.selected_key()       # valor de la columna is_key de la fila actual
grid.select_key(key)
```

Senales: `rowSelected(key)`, `rowActivated(key)` (doble clic o Enter),
`filtersChanged()`, `stateChanged(dict)`, `subtableKeyRequested(key)`.

## Subtablas con lazy loading

Marcar la columna clave del padre con `is_key=True`.

```python
grid.set_subtable_config(SUB_COLUMNS, summary=True,
                         title="Detalle - documento {KEY}")
grid.set_expandable(True)

# Sincrono: el callback devuelve las filas
grid.set_subtable_loader(lambda key: consultar(key))

# Asincrono: responder con load_subtable_data
grid.subtableKeyRequested.connect(pedir_filas)
grid.load_subtable_data(filas, key=key)

# Datos precargados por fila de origen
grid.set_subtable_data({0: [[...], [...]]}, ["Cuenta", "Debito"])
```

Titulo dinamico: `{KEY}` es la clave de la fila padre y `{Columna}` cualquier
columna del padre (por titulo o clave) con su formato; tambien puede ser una
funcion que recibe los valores de la fila. `grid.sub_grid()` devuelve el grid
anidado, que admite a su vez `set_expandable` y otro loader (varios niveles).

## Temas y tokens

Hay dos temas: `light` y `dark` (en `powergrid/styles/*.qss`). Un tema define
tokens con `@define nombre valor;` y puede heredar con `@extends light;`.

```python
grid.set_style("dark")
grid.set_tokens({"accent": "#16a34a", "header_bg": "#ecfdf5"})
grid.tokens()      # tokens vigentes
```

Tokens principales: `surface`, `text`, `muted`, `border`, `header_bg`,
`header_text`, `filter_bg`, `input_bg`, `input_border`, `op_bg`, `op_text`,
`accent`, `accent_text`, `accent_soft`, `selection_bg`, `selection_text`, `hover`,
`zebra`, `summary_bg`, `danger`, `font_family`, `font_size`, `radius`,
`radius_small` y `badge_<rol>_bg` / `badge_<rol>_text`.

## Exportar y copiar

```python
grid.copy_table()                              # TSV al portapapeles
grid.export_excel("/ruta/salida.xlsx")         # guarda y abre
grid.export_excel(save_dialog=True)            # pide la ruta
grid.export_excel(path, open_file=False)
```

El Excel respeta columnas visibles en orden visual, filas filtradas y orden
actual, con celdas tipadas (numeros, fechas), formato de numero equivalente y los
colores del tema. Requiere `openpyxl`; si falta, la opcion del menu queda
deshabilitada.

## Demos

En `examples/powergrid_examples/`: `demo_contable.py`, `demo_style_contable.py`
(temas y tokens), `demo_lazy_subtables.py`, y `demo_nomina_db.py` /
`demo_full_powergrid.py` (SQLite `example_db_sql/nomina.db`, generada con
`build_db.py` a partir de un Excel de origen no versionado).
