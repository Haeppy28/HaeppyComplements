# Changelog

Las notas de version de HaeppyComplements siguen
[Keep a Changelog](https://keepachangelog.com/es/1.1.0/) y
[SemVer](https://semver.org/lang/es/).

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
