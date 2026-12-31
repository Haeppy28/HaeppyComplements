# PG-10 y HTG-07 · Resúmenes y filtros

Estos ajustes se aplican a **PowerGrid** y **HaeppyTreeGrid**. Están disponibles a partir de HaeppyComplements 2.4.0.

La actualización 2.4.1 incorpora la herencia de colores. Cuando esté publicada, podrás instalarla con `python -m pip install --upgrade "haeppycomplements[excel]==2.4.1"`. El extra `excel` incluye openpyxl.

## Probar en la Gallery

Desde la raíz del repositorio con el entorno del proyecto activo, ejecuta uno de estos comandos.

```powershell
python gallery/main.py --pg10
python gallery/main.py --htg07
```

Puedes alternar entre ambas tablas en el selector superior. Pulsa **Vaciar resúmenes**, elige **Suma** debajo de Presupuesto y Ejecutado, y abre **Resumen calculado…** debajo de Cumplimiento. Elige Ejecutado, Dividir, Presupuesto y Porcentaje. El orden de configuración de las celdas es libre.

El ejemplo suma $1.220.000 ejecutados y $1.500.000 presupuestados. El cumplimiento es **81,33 %**. Si filtras Regional por Sur verás **105,00 %**. El cálculo usa los importes originales y evita promediar los porcentajes individuales. Al pasar el cursor sobre **ƒx** se muestran las operaciones y las columnas de origen.

## Configuración desde Python

En una aplicación PySide6 con una instancia de QApplication, puedes crear una tabla así.

```python
from haeppycomplements.powergrid import ColumnDef, PowerGrid, SummaryCalculation

columns = [
    ColumnDef("regional", "Regional"),
    ColumnDef("presupuesto", "Presupuesto", type="number"),
    ColumnDef("ejecutado", "Ejecutado", type="number"),
    ColumnDef("cumplimiento", "Cumplimiento", type="number"),
]
rows = [
    ["Sur", 200_000, 210_000, 105],
    ["Norte", 300_000, 100_000, 100 / 3],
    ["Este", 1_000_000, 910_000, 91],
]
grid = PowerGrid(columns, rows, summary=True)
grid.set_summary("presupuesto", "sum")
grid.set_summary("ejecutado", "sum")
grid.set_summary_calculation(
    "cumplimiento",
    SummaryCalculation(
        left="ejecutado", operation="divide", right="presupuesto",
        format="percentage", decimals=2,
    ),
)
assert grid.summary_value("cumplimiento") == "81,33 %"
ratio = grid.summary_raw_value("cumplimiento")  # 0.813333...
config = grid.summary_calculation("cumplimiento")
```

Para usar HaeppyTreeGrid, sustituye la construcción de la tabla y aplica las mismas llamadas de configuración.

```python
from haeppycomplements.haeppytreegrid import HaeppyTreeGrid, TreeNode

leaves = [
    TreeNode(name, name, data=dict(presupuesto=budget, ejecutado=spent, cumplimiento=pct))
    for name, budget, spent, pct in rows
]
grid = HaeppyTreeGrid(columns, nodes=[TreeNode("root", "Empresa", leaves, expanded=True)])
grid.set_summary("presupuesto", "sum")
grid.set_summary("ejecutado", "sum")
grid.set_summary_calculation("cumplimiento", config)
```

| Opción | Uso |
|---|---|
| `left`, `right` | Claves de columnas numéricas con resúmenes simples. |
| `operation` | `add`, `subtract`, `multiply` o `divide`. La resta y la división respetan el orden de los operandos. |
| `format` | `number` por defecto. `percentage` multiplica por cien al mostrar el resultado. |
| `decimals` | De 0 a 15, con 2 por defecto. |

La configuración afecta a la barra de resumen. Los valores de detalle y las consolidaciones de las ramas se configuran aparte. El resultado sigue el alcance activo de la tabla. Para totales externos, el proveedor debe devolver ambos operandos numéricos con las claves de las columnas.

Si falta un resumen o el divisor es cero, la barra muestra **—** y `summary_raw_value()` devuelve `None`. Se rechazan referencias a sí misma y cálculos encadenados. Puedes quitar la fórmula con `grid.clear_summary_calculation("cumplimiento")` o sustituirla por una operación normal mediante `set_summary()`.

## Filtros

1. Escribe **Sur** en Regional y pulsa la flecha del encabezado o haz clic derecho.
2. Elige **Filtrar por valores**. Aparecen los valores disponibles según los filtros de las otras columnas. Solo quedan marcadas las coincidencias.
3. Añade Norte y pulsa **Aplicar** para sustituir el texto por la selección. **Cancelar** conserva los filtros anteriores. **Quitar** limpia los filtros de esa columna.
4. El embudo azul identifica una selección por valores incluso cuando la fila de filtros está oculta. La **×** borra únicamente el texto de la caja en la que aparece.
5. En Fecha, despliega el año y el mes para marcar días individuales. La casilla parcial indica que hay descendientes seleccionados. Al buscar en el panel, el control de selección general actúa sobre los resultados visibles.

Arrastra la esquina inferior derecha. Cada tabla recuerda la última dimensión usada durante la vida del componente. En fuentes remotas, la lista depende de los valores distintos que devuelva el proveedor. Para mostrar también valores de otras páginas, envía las opciones de la columna sin restringirlas por su propio filtro.

## Vistas y Excel

`save_state()` incluye `summary_calculations` cuando hay cálculos. Guarda la estructura JSON en la aplicación y recupérala mediante `restore_state()`. Las vistas anteriores sin esta clave siguen siendo válidas. En PowerGrid usa `save_state(include_filters=True)` para conservar también los filtros.

Para exportar usa la configuración avanzada de cada componente, con los resúmenes visibles e `include_summary=True`. Se requiere el extra de Excel.

```python
from haeppycomplements.powergrid import ExcelExportConfig
from haeppycomplements.haeppytreegrid import TreeExcelExportConfig

# PowerGrid
config = ExcelExportConfig(include_summary=True, value_mode="typed", open_file=False)
# HaeppyTreeGrid
tree_config = TreeExcelExportConfig(include_summary=True, value_mode="typed")
```

Pasa la configuración correspondiente a `grid.export_excel("informe.xlsx", config=config)`. El modo `typed` conserva el número y su formato, `display` escribe el texto mostrado y `raw` escribe el valor original. El resultado calculado se guarda como valor al exportar. Si modificas las celdas de Excel posteriormente, tendrás que recalcularlo fuera de la tabla.


## Paletas de PowerGrid y HaeppyTreeGrid en 2.4.1

La forma más sencilla de cambiar el color de los controles es indicar el acento en cada tabla. Puedes hacerlo al construirla mediante `tokens=` o después mediante `set_tokens()`. La paleta es local a cada instancia.

```python
grid.set_tokens({"accent": "#08765d"})
```

Cuando personalizas el acento, He calcula un fondo suave a partir de la superficie de la tabla y elige blanco o negro para las marcas y el texto sobre el acento. Si la aplicación ya tiene colores corporativos definidos, puedes suministrarlos directamente.

```python
grid.set_tokens({
    "accent": "#08765d",
    "accent_soft": "#def4ec",
    "accent_text": "#ffffff",
})
```

Para separar el color de un control del resto de la paleta, configura uno o más de estos tokens.

| Token | Control | Por defecto |
|---|---|---|
| `filter_check_bg` | Casilla marcada o parcial | `accent` |
| `filter_check_mark` | Marca o guion | `accent_text` |
| `filter_indicator` | Embudo activo | `accent` |
| `filter_indicator_bg` | Fondo del embudo | `accent_soft` |
| `summary_calculation` | ƒx y resultado | `accent` |
| `menu_icon` | Iconos del menú | `muted` |
| `header_indicator` | Flecha del encabezado | Tono del tema o `muted` personalizado |
| `frozen_divider` | Separador de columnas congeladas | Color del tema o derivado del acento |

`set_tokens()` combina los valores con los ajustes anteriores. Un color específico se conserva al cambiar el acento. Para consultar la paleta efectiva usa `grid.tokens()`. Las definiciones explícitas de un archivo QSS de PowerGrid se respetan, y la aplicación puede sobrescribirlas con tokens.

En HaeppyTreeGrid se mantiene la configuración del árbol mediante `TreeStyle`. Los tokens explícitos de la tabla tienen prioridad sobre los colores del árbol, incluso después de llamar a `set_tree_style()`. Las dimensiones, la sangría y los iconos del árbol se conservan al cambiar la paleta.

```python
from haeppycomplements.haeppytreegrid import HaeppyTreeGrid, TreeStyle, ColumnDef

tree = HaeppyTreeGrid(
    [ColumnDef("centro", "Centro de costo"), ColumnDef("codigo", "Código")],
    style=TreeStyle(accent="#08765d", row_height=32),
    tokens={"summary_calculation": "#6b409c"},
)
tree.set_tokens({"accent": "#ae452a"})
assert tree.tokens()["filter_indicator"] == "#ae452a"
assert tree.tokens()["summary_calculation"] == "#6b409c"
```

El cambio se aplica a los controles de la tabla y los paneles abiertos. Los colores de reglas condicionales, advertencias y errores siguen su configuración propia. Para que el cambio de acento llegue a los controles dibujados con Qt, usa los tokens de He o las directivas `@define` del tema. Una regla CSS aislada para un botón no modifica la paleta de la tabla.
