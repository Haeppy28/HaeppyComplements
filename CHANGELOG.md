# Changelog

Las notas de version de HaeppyComplements siguen
[Keep a Changelog](https://keepachangelog.com/es/1.1.0/) y
[SemVer](https://semver.org/lang/es/).

## [2.0.2] - 2026-12-05

### Corregido

- Las casillas marcadas de los menús de la tabla (operadores de filtro y
  demás opciones marcables) muestran la palomita: el estilo solo pintaba la
  casilla de color. La imagen se genera en el color `accent_text` del tema.

## [2.0.1] - 2026-12-03

### Corregido

- La barra de resumen ya no aparece un instante como ventana suelta al crear
  un `PowerGrid(summary=True)`: se crea con padre antes de hacerse visible.

## [2.0.0] - 2026-12-02

Rediseno de **PowerGrid**. Version con cambios incompatibles.

### Añadido

- Encabezado de dos niveles: titulo y fila de filtros alineada a cada columna
  (los editores se posicionan desde la geometria real del encabezado).
- 13 operadores de filtro con selector por columna: contiene, empieza/termina,
  igual, distinto, mayor/menor (con igual) y entre; con sus negaciones.
- Varios valores separados por `;` en cualquier operador; busqueda sin
  acentos ni mayusculas.
- Comparaciones tipadas de numeros y fechas, con periodos parciales de fecha.
- Tipos de columna `datetime` y `badge`; formato numerico `es_CO`.
- Panel "Columnas" (mostrar, ocultar, restablecer), columnas movibles.
- Barra de resumen alineada con `distinct` ademas de las operaciones previas.
- `save_state()` / `restore_state()` y senal `stateChanged`.
- Temas `light` y `dark` por tokens (`@define`, `@extends`) y `set_tokens()`.
- Excel con celdas tipadas y colores del tema.
- Modelo y proxy propios con rendimiento alto en decenas de miles de filas.

### Cambiado

- Nueva API: `PowerGrid(columns, rows, ...)`; `ColumnDef(key, title, ...)` con
  clave distinta del titulo; `set_rows`, `visible_rows`, `set_filters_visible`,
  `set_subtable_config(columns, summary=..., filters=...)`.
- Las demos usan la API 2.0 y viven en `examples/powergrid_examples/`.

### Corregido

- Numeros y fechas se ordenaban como texto.
- El formato numerico de la columna se ignoraba en la celda mostrada.
- `;` (varios valores) solo funcionaba con "contiene".
- Los editores de filtro se posicionaban con un desplazamiento fijo (`x + 16`).

### Eliminado

- `setup_table`, `filter_type`, `summaries=`, `data=`, `load_data`, `get_data`,
  `is_filter_visible` / `set_filter_visible`, `set_menu_icons`,
  `style_preset` / `set_style_preset` / `load_style_from_file`.
- Los presets `default_style`, `modern_blue`, `modern_teal`, `dark_blue` y
  `violaceo_blue` (reemplazados por `light` y `dark`), iconos sin uso,
  `examples/example_style`, `examples/example_icons` y la guia de estilos 1.x.

## [1.0.0] - 2026-08-19

Primera release: **PowerGrid** como primer componente de HaeppyComplements.

### Añadido

- Paquete instalable `haeppycomplements` con el componente `powergrid`
  (`haeppycomplements.powergrid`).
- API publica de PowerGrid: `PowerGrid` (fabrica, alias de `setup_table`),
  `PowerTableView`, `ColumnDef`.
- Filtros por caja y por menu contextual encadenados (como Excel), con
  operadores `contains`, `not_contains`, `=`, `!=`, `>`, `<`, `>=`, `<=`, `between`.
- Columna de fechas agrupada en arbol **Ano -> Mes -> Fecha contraido** por
  defecto, con seleccion jerarquica y busqueda.
- Resumenes: `sum`, `count`, `avg`, `min`, `max`.
- Subtablas anidadas con **lazy loading** (sincrono y asincrono por senal).
- Exportacion a Excel (`.xlsx`) con estilos, columnas ocultas y filas filtradas
  (extra opcional `haeppycomplements[excel]`).
- Copia al portapapeles en TSV.
- 5 estilos intercambiables en caliente: `moderno`, `clasico`, `oscuro`,
  `teal_green_style`, `violaceo_blue_style`.
- Estilos por **tokens de color** (`VALORES DE MAQUINA` en cada `.qss`):
  editar el bloque retematiza todo PowerGrid.
- Iconos del menu del encabezado **parametrizables** por accion y estado
  (normal / checked / selected / selected_checked / disabled).
- Tipos de columna: texto, numero, fecha, combo, checkbox.
- Suite de tests (pytest) con Qt offscreen y CI en GitHub Actions.

### Cambiado

- El paquete `PowerGrid` pasa a ser el componente `haeppycomplements.powergrid`.
  La importacion recomendada es
  `from haeppycomplements.powergrid import PowerGrid`.
- `ejemplos/` ahora es `examples/`.

### Eliminado

- Dependencia `pandas` del extra `excel` (solo se usa `openpyxl`).
- Artefactos de instalacion antigua (`PowerGrid.egg-info`, `setup.py`,
  `requeriments.txt`).
