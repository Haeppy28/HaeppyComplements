# HaeppyComplements

**Versión 2.4.1** · [Paletas personalizadas en PowerGrid y HaeppyTreeGrid](https://github.com/Haeppy28/HaeppyComplements/blob/main/docs/ajustes_powergrid_treegrid.md#paletas-de-powergrid-y-haeppytreegrid-en-241)

**Versión 2.4.0** · [PG-10 y HTG-07 · Resúmenes calculados, filtros y menús](https://github.com/Haeppy28/HaeppyComplements/blob/main/docs/ajustes_powergrid_treegrid.md)

**Versión 2.3.0** · [Guía de actualización, ejemplos y novedades de la fase 2](https://github.com/Haeppy28/HaeppyComplements/blob/main/docs/guia_haeppycomplements_2_3_0.md)

Suite de **componentes PySide6 reutilizables** para construir aplicaciones de
escritorio de forma rapida, consistente y escalable.

El primer componente es **PowerGrid**, una tabla avanzada con filtros en el
encabezado, resumenes, subtablas con *lazy loading*, exportacion a Excel y estilos
intercambiables en caliente.

**HaeppyTreeGrid** combina la jerarquía de HaeppyTree con columnas, filtros y
resúmenes de PowerGrid. Ejecuta `python gallery/main.py --htg01` y consulta el
[manual de HaeppyTreeGrid](docs/haeppytreegrid_manual.md).
Para probar la edición, validación, fórmulas y seguimiento de cambios, ejecuta
`python gallery/main.py --htg02`.
Para probar reglas por celda, fila y rama, barras de progreso, columnas
congeladas y encabezados multinivel, ejecuta `python gallery/main.py --htg03`.
HaeppyTreeGrid congela la columna jerárquica por defecto. Usa `frozen_count=0`
para desplazar todas las columnas.
Ejecuta `python gallery/main.py --htg04` para probar las vistas JSON y el traslado
de centros entre áreas. La aplicación gestiona la persistencia y activa los
movimientos con `set_drag_drop(True)`.
Para exportar a Excel instala el extra `excel` y ejecuta
`python gallery/main.py --htg05`. El menú azul permite elegir el alcance,
las fórmulas y los estilos del libro.
Prueba la carga diferida con `python gallery/main.py --htg06`. La demostración
simula cinco áreas con 20.000 centros cada una y solicita los datos por bloques.
Consulta el [contrato del proveedor](docs/haeppytreegrid_manual.md#htg-06) para
conectar tu origen de datos por función o mediante señales.

**HaeppyTree** permite buscar, marcar y reorganizar nodos. Prueba
`python gallery/main.py --ht01` y consulta el [manual de HaeppyTree](docs/haeppytree_manual.md).

```python
from haeppycomplements.haeppytree import HaeppyTree, TreeNode

# Dentro de una aplicación PySide6 con QApplication inicializada
tree = HaeppyTree(drag_drop=True)
tree.set_nodes([TreeNode("COM", "Comercial", children=[TreeNode("NOR", "Regional Norte")])])
```

Prueba el [formato y ordenamiento independientes](docs/powergrid_manual.md#pg-09)
con `python gallery/main.py --pg09`. Para ordenar y sumar importes conservando la
escritura del archivo, usa `ColumnDef("valor", type="number", preserve_display=True)`.
En Excel puedes elegir entre valores tipados, texto visible y datos originales.

Prueba la [exportación avanzada a Excel](docs/powergrid_manual.md#pg-08)
con `python gallery/main.py --pg08`. Elige el tema y usa **Opciones de Excel**
en el menú de la tabla. Requiere el extra `excel`.

Prueba la [paginación y carga diferida](docs/powergrid_manual.md#pg-07) con
`python gallery/main.py --pg07`. La navegación es opcional. Puedes trabajar
con [datos locales](examples/powergrid_examples/demo_paging_local.py) o
proporcionar páginas desde [SQLite](examples/powergrid_examples/demo_paging_sqlite.py)
o [un servicio externo](examples/powergrid_examples/demo_paging_external.py).

Prueba los [encabezados multinivel](docs/powergrid_manual.md#pg-06) con
`python gallery/main.py --pg06`. Cambia **Niveles** entre 1, 2 y 3 y pulsa
**Final** para ver los grupos de liquidación con las primeras columnas fijas.
Consulta el [ejemplo básico](examples/powergrid_examples/demo_headers.py) y el
[ejemplo con estilos y eventos](examples/powergrid_examples/demo_headers_advanced.py).

Prueba las [columnas congeladas](docs/powergrid_manual.md#pg-05) con
`python gallery/main.py --pg05`. Haz clic derecho sobre **Empresa**, elige
**Congelar hasta esta columna** y pulsa **Final** para consultar los pagos.

PowerGrid permite [validar y rastrear ediciones](docs/powergrid_manual.md#pg-01)
sin imponer una interfaz de guardado. Desde la raíz del repositorio, con el
entorno de desarrollo activo, ejecuta `python gallery/main.py`. Haz doble clic
en **Comisión** y escribe `6` para indicar 6 %. Las opciones inferiores controlan
la presentación de los cambios y errores en la galería.

Para probar el [formato condicional](docs/powergrid_manual.md#pg-02), ejecuta
`python gallery/main.py --pg02`. Haz clic en **PowerGrid** en el panel lateral
para alternar entre las demostraciones. Consulta también los ejemplos de
[reglas básicas](examples/powergrid_examples/demo_conditional.py) y
[comparación entre columnas](examples/powergrid_examples/demo_conditional_advanced.py).

Prueba las [vistas de usuario](docs/powergrid_manual.md#pg-03) con
`python gallery/main.py --pg03`. He entrega una configuración serializable.
La aplicación asigna los identificadores y controla el almacenamiento.
Consulta los ejemplos de [vistas en memoria](examples/powergrid_examples/demo_views.py)
y [persistencia JSON](examples/powergrid_examples/demo_views_json.py).

Para explorar [agrupaciones y subtotales](docs/powergrid_manual.md#pg-04),
ejecuta `python gallery/main.py --pg04`. Elige **Regional → Empresa** y pulsa
el encabezado de un grupo para contraerlo. Consulta el [ejemplo básico](examples/powergrid_examples/demo_groups.py)
y el [ejemplo con cumplimiento ponderado](examples/powergrid_examples/demo_groups_advanced.py).

Ejemplos independientes de [edición](examples/powergrid_examples/demo_editing.py)
y [validación](examples/powergrid_examples/demo_validation.py).

```
HaeppyComplements
├── powergrid     (ya disponible)
├── componente2   (futuro)
├── componente3   (futuro)
└── ...
```

Cada componente vive en un subpaquete propio de `haeppycomplements`, totalmente
independiente de los demas: agregar un componente nuevo no toca nada existente.

---

## Instalacion

```bash
pip install haeppycomplements          # base (PySide6 incluido)
pip install "haeppycomplements[excel]" # + exportacion a Excel (openpyxl)
```

Desde GitHub (pre-publicacion):

```bash
pip install git+https://github.com/Haeppy28/HaeppyComplements.git
```

Desarrollo local (clonado del repositorio):

```bash
pip install -e .[dev]    # instalacion editable + pytest
```

**Requisitos:** Python >= 3.9.

---

## Uso basico (PowerGrid)

```python
from haeppycomplements.powergrid import PowerGrid, ColumnDef

columns = [
    ColumnDef("nombre", "Nombre", width=180, is_key=True),
    ColumnDef("correo", "Correo", width=220),
    ColumnDef("ingreso", "Ingreso", type="date", width=110, format="dd/MM/yyyy"),
    ColumnDef("salario", "Salario", type="number", width=120, format="$#,##0.00",
              summary="sum"),
    ColumnDef("estado", "Estado", type="badge", width=110,
              badges={"Activo": "success", "Inactivo": "muted", "Pendiente": "warning"}),
]
rows = [
    ["Ana Gomez", "ana@ejemplo.co", "15/01/2024", 4500000, "Activo"],
    ["Luis Perez", "luis@ejemplo.co", "02/03/2025", 3200000, "Pendiente"],
]

grid = PowerGrid(columns, rows, summary=True)   # filtros en el encabezado
grid.set_filter("estado", "eq", "Activo")
grid.set_style("dark")                           # "light" (por defecto) o "dark"
```

`ColumnDef(key, title=None, type="text", ...)`: la clave identifica la columna en
la API y el titulo es lo que ve el usuario. Las filas pueden ser listas, dicts
(por clave) u objetos (atributo con el nombre de la clave).

PowerGrid 2.0 cambio varias cosas de la API; ver [CHANGELOG.md](CHANGELOG.md)
para migrar desde 1.x. Tambien se exportan `PowerTableView` (alias de
`PowerGrid`) y `ColumnDef`.

### Lo que trae PowerGrid

| Area | Funcionalidades |
|---|---|
| **Filtros** | Una caja por columna en el encabezado con selector de operador (contiene, empieza por, `=`, `>=`, entre, ...), varios valores con `;`, sin acentos ni mayusculas, y menu de valores estilo Excel |
| **Orden y tipos** | Numeros y fechas se ordenan por su valor real (no como texto) y respetan el formato `es_CO` |
| **Fechas** | Arbol **Ano -> Mes -> Fecha** con seleccion jerarquica y busqueda |
| **Resumenes** | `count`, `distinct`, `sum`, `avg`, `min`, `max` alineados bajo cada columna; se cambian con clic |
| **Columnas** | `text`, `number`, `date`, `datetime`, `badge`, `checkbox`, `combo`; mover, ocultar y redimensionar; panel "Columnas" |
| **Subtablas** | Detalle por fila, anidable, con *lazy loading* sincrono y asincrono |
| **Vista** | `save_state()` / `restore_state()` guardan columnas, orden, anchos y resumen |
| **Exportar/Copiar** | Excel (`.xlsx`) tipado y con el tema; portapapeles TSV |
| **Temas** | `light` y `dark` por **tokens de color**, personalizables con `set_tokens({...})` |

Documentacion detallada del componente: [docs/powergrid_manual.md](docs/powergrid_manual.md).

---

## Estructura del repositorio

```
HaeppyComplements/
├── src/haeppycomplements/
│   ├── __init__.py          # version + registro de componentes
│   └── powergrid/           # componente PowerGrid
│       ├── ui/  core/  features/
│       ├── styles/*.qss     # temas light y dark por tokens
│       └── resources/*.svg  # iconos
├── examples/powergrid_examples/   # demos (requieren Python + PySide6)
├── tests/                   # pytest (Qt offscreen)
└── docs/                    # manuales por componente
```

## Ejemplos

Las demos viven en `examples/powergrid_examples/` y se ejecutan desde la raiz del proyecto
(recomendado con `pip install -e .`):

```bash
python examples/powergrid_examples/demo_full_powergrid.py   # demo completa (requiere nomina.db)
python examples/powergrid_examples/demo_contable.py
python examples/powergrid_examples/demo_style_contable.py
python examples/powergrid_examples/demo_lazy_subtables.py
python examples/powergrid_examples/demo_nomina_db.py        # requiere: python examples/powergrid_examples/example_db_sql/build_db.py
```

## Tests

```bash
pip install -e .[dev]
pytest
```

La suite corre con Qt en modo `offscreen` (sin pantalla), apta para CI local
y GitHub Actions.

## Publicacion

- **Version:** se toma de `haeppycomplements/__init__.py::__version__` (un solo
  origen). Actual semantica: `MAYOR.MENOR.PATCH`.
- **Releases:** cada release publica se marca con un tag `vX.Y.Z` en GitHub;
  el workflow de GitHub Actions construye el wheel/sdist y lo publica en PyPI.
- **Historial:** ver [CHANGELOG.md](CHANGELOG.md).

## Licencia

[MIT](LICENSE) - Copyright (c) 2026 Haeppy28
