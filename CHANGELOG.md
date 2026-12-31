# Changelog

Las notas de version de HaeppyComplements siguen
[Keep a Changelog](https://keepachangelog.com/es/1.1.0/) y
[SemVer](https://semver.org/lang/es/).

## [2.4.1] - Preparada para publicación

- PowerGrid y HaeppyTreeGrid aplican la paleta activa a casillas del filtro, embudos, resúmenes calculados, menús e indicadores.
- Un acento personalizado genera colores complementarios automáticamente. Los colores definidos expresamente por la aplicación tienen prioridad.
- HaeppyTreeGrid incorpora `tokens` y `set_tokens()` y sincroniza los controles con `TreeStyle`, incluidas las columnas congeladas.

## [2.4.0] - Publicada

### PowerGrid y HaeppyTreeGrid

- PG-10 y HTG-07 incorporan resúmenes calculados con suma, resta, multiplicación y división. Las vistas guardan la configuración y Excel conserva el valor y el formato del resultado.
- Cada celda de la barra de resumen conserva su ancho y puede configurarse en cualquier orden.
- El filtro por valores preselecciona las coincidencias del encabezado. Aplicar sustituye el texto de esa columna y cancelar conserva la selección anterior.
- El panel de valores recuerda su tamaño durante la sesión. Incluye casillas triestado, búsqueda y fechas agrupadas por año y mes.
- Los encabezados muestran el acceso al menú, los filtros por valores activos y un botón de limpieza. La Gallery incorpora las opciones `--pg10` y `--htg07`.

[Guía de uso de la versión 2.4.0](docs/ajustes_powergrid_treegrid.md)

## [2.3.0] - Publicada

### HaeppyTree y HaeppyTreeGrid

- HTG-06 incorpora carga por ramas mediante funciones o señales, caché opcional, administración de memoria, consultas remotas, restauración progresiva de vistas y exportación del proveedor a Excel sin poblar el árbol visual.

- HTG-05 añade exportación de HaeppyTreeGrid a Excel con jerarquía, filas visibles o detalle plano, rutas, fórmulas opcionales, estilos y barras de progreso. Admite archivo, bytes y procesamiento asíncrono cancelable.

- HTG-04 añade vistas JSON v2, distribución de columnas independiente, restauración de estados v1 y movimientos jerárquicos con validación, historial y reversión en HaeppyTreeGrid.

- HTG-03 incorpora formato condicional, barras de progreso, encabezados multinivel y columnas congeladas en HaeppyTreeGrid. La primera columna se congela por defecto. Se puede desactivar con `frozen_count=0`.

- HTG-02 añade edición, validación de celdas, nodos, ramas y lotes, seguimiento de cambios, columnas calculadas y agregaciones personalizadas. Ambas barras de desplazamiento usan el estilo de PowerGrid.

- HaeppyTreeGrid (HTG-01) con filtros por columna, orden entre hermanos, consolidación de ramas independiente del resumen y dos ejemplos en Gallery.

- HaeppyTree (HT-01) con búsqueda y resaltado, casillas triestado, movimientos validados y estado serializable. Incluye ejemplos de organización y permisos en la Gallery.

## [2.2.1] - 2026-12-23

### Correcciones de PowerGrid

- Esc cancela la edición activa y conserva los demás cambios pendientes.
- Los editores de texto y números ocupan toda la celda, incluido el espacio del relleno horizontal.
- Al cerrar la ventana, el filtro de eventos evita acceder a una tabla que Qt ya destruyó.

## [2.2.0] - 2026-12-22

[Guía de PG-09](docs/powergrid_manual.md#pg-09)

### Añadido

- PG-09 permite conservar el texto de importes, personalizar la interpretación,
  presentación y clave de orden por columna, y capturar errores con
  `formattingError`. La Gallery incluye la demostración `--pg09`.
- `ExcelExportConfig.value_mode` permite elegir valores tipados, texto visible
  o valores originales desde Python y el menú de PowerGrid.

## [2.1.0] - 2026-12-22

[Guía de actualización y ejemplos de PowerGrid](docs/guia_haeppycomplements_2_1_0.md)

### Añadido

- PG-08 incorpora `ExcelExportConfig`, opciones en el menú, estilos de la vista,
  encabezados combinados, paneles inmovilizados, grupos y fórmulas. Incluye
  exportación asíncrona cancelable con proveedor por bloques y una demostración
  en la Gallery. Las llamadas sin configuración conservan la hoja plana.

- PG-07. Paginación local y externa, carga acumulativa con botón o al
  desplazarse, caché LRU opcional, ediciones pendientes por clave y
  preferencias de navegación en vistas v7. La Gallery incluye un proveedor
  simulado, un caso de error recuperable y dos alcances del resumen.

- PG-06. Encabezados multinivel en PowerGrid con grupos por clave de columna,
  estilos por nivel y grupo, eventos y sincronización con columnas congeladas.
  Las vistas v6 guardan la visibilidad y el número de niveles.

- PG-05. Columnas congeladas a la izquierda, menú contextual y vistas v5.
  Las barras de desplazamiento de PowerGrid tienen extremos redondeados y
  colores personalizables en los temas claro y oscuro.

- PG-04. Grupos multinivel, subtotales en encabezado y pie, cálculos
  personalizados, estilos e iconos por aplicación. La barra de resumen
  existente conserva los totales filtrados. Las vistas agrupadas usan v4.
- PG-03. Vistas con nombre, vista predeterminada, restauración de filtros en
  bloque y detección de cambios. Se conserva el estado v2 por defecto. Las
  vistas nuevas usan v3 y pueden intercambiarse como JSON.
- PG-02. Formato condicional de PowerGrid por celda o fila, condiciones
  personalizadas, prioridades, consultas y demostración en la galería.

- PG-01. Edición condicional, validación por columna, seguimiento opcional de
  celdas y filas, confirmación, reversión y señales de PowerGrid.
- Galería ejecutable desde el repositorio y ejemplos de edición y validación.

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

- PG-07. Paginación local y externa, carga acumulativa con botón o al
  desplazarse, caché LRU opcional, ediciones pendientes por clave y
  preferencias de navegación en vistas v7. La Gallery incluye un proveedor
  simulado, un caso de error recuperable y dos alcances del resumen.

- PG-06. Encabezados multinivel en PowerGrid con grupos por clave de columna,
  estilos por nivel y grupo, eventos y sincronización con columnas congeladas.
  Las vistas v6 guardan la visibilidad y el número de niveles.

- PG-05. Columnas congeladas a la izquierda, menú contextual y vistas v5.
  Las barras de desplazamiento de PowerGrid tienen extremos redondeados y
  colores personalizables en los temas claro y oscuro.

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

- PG-07. Paginación local y externa, carga acumulativa con botón o al
  desplazarse, caché LRU opcional, ediciones pendientes por clave y
  preferencias de navegación en vistas v7. La Gallery incluye un proveedor
  simulado, un caso de error recuperable y dos alcances del resumen.

- PG-06. Encabezados multinivel en PowerGrid con grupos por clave de columna,
  estilos por nivel y grupo, eventos y sincronización con columnas congeladas.
  Las vistas v6 guardan la visibilidad y el número de niveles.

- PG-05. Columnas congeladas a la izquierda, menú contextual y vistas v5.
  Las barras de desplazamiento de PowerGrid tienen extremos redondeados y
  colores personalizables en los temas claro y oscuro.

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
