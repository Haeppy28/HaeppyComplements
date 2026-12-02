# HaeppyComplements

Suite de **componentes PySide6 reutilizables** para construir aplicaciones de
escritorio de forma rapida, consistente y escalable.

El primer componente es **PowerGrid**, una tabla avanzada con filtros en el
encabezado, resumenes, subtablas con *lazy loading*, exportacion a Excel y estilos
intercambiables en caliente.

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
