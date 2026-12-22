# HaeppyComplements 2.1.0 · Guía de PowerGrid

**Actualización desde 2.0.2** · Python 3.9 o superior · PySide6 · Excel opcional

Si ya usas PowerGrid, conserva tus importaciones. Puedes activar las mejoras por pantalla.
Empieza por una copia de los datos de prueba y compara los totales con tu versión anterior.

[Instalación](#instalar) · [Ejemplo ejecutable](#ejemplo) · [Pruebas rápidas](#pruebas) · [Referencia de las ocho mejoras](#referencia)

<a id="instalar"></a>
## 1. Actualiza tu proyecto

En la terminal del **otro proyecto**, activa su entorno virtual. Estos comandos de PowerShell
usan el mismo intérprete para instalar y verificar la biblioteca.

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip show haeppycomplements
python -m pip install --upgrade "haeppycomplements[excel]==2.1.0"
python -m pip check
python -c "import sys, haeppycomplements as he; print(sys.executable, he.__version__, he.__file__)"
```

Debes ver **2.1.0** y una ruta de ese entorno. Si tu aplicación está abierta, reiníciala.
Si aparece otra versión, revisa el intérprete del IDE y si hay una copia local de la biblioteca
que oculte la instalación. Sin Excel puedes instalar `haeppycomplements==2.1.0`.
Si fijas dependencias, actualiza también `requirements.txt` o el archivo de bloqueo que uses.

Para volver a 2.0.2, restaura primero el código y las vistas guardadas de la versión anterior.
Después ejecuta `python -m pip install "haeppycomplements[excel]==2.0.2"`.
Guarda una copia de tus vistas antes de probar la migración.

| Necesidad | Función nueva | Punto de entrada |
|---|---|---|
| Corregir importes y guardar solo lo modificado | [PG-01](#pg-01) | `track_changes`, `validate_all`, `get_changes` |
| Destacar descuentos o incumplimientos | [PG-02](#pg-02) | `ConditionalRule`, `ConditionalStyle` |
| Recuperar la configuración por usuario | [PG-03](#pg-03) | `create_view`, `view_to_json`, `apply_view` |
| Revisar resultados por regional y empresa | [PG-04](#pg-04) | `GroupConfig`, `GroupLevel` |
| Mantener el asesor a la vista | [PG-05](#pg-05) | `frozen_count`, `freeze_until` |
| Organizar columnas por concepto | [PG-06](#pg-06) | `HeaderConfig`, `HeaderGroup` |
| Consultar un volumen grande por bloques | [PG-07](#pg-07) | `PagingConfig`, `PageCacheConfig` |
| Exportar la vista o todos los filtrados | [PG-08](#pg-08) | `ExcelExportConfig`, `export_excel_async` |

<a id="ejemplo"></a>
## 2. Una liquidación de comisiones ejecutable

Guarda el bloque en `probar_powergrid.py` y ejecuta `python probar_powergrid.py`.
Si lo integras en una aplicación PySide6 existente, reutiliza su `QApplication` y su bucle de eventos.

```python
import sys
from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QPushButton, QLabel
from haeppycomplements.powergrid import (
    ColumnDef, PowerGrid, ConditionalRule, ConditionalStyle,
    ExcelExportConfig, GroupConfig, HeaderConfig, HeaderGroup, PagingConfig,
)

app = QApplication(sys.argv)
ventana = QWidget()
ventana.setWindowTitle("Prueba de PowerGrid 2.1.0")
layout = QVBoxLayout(ventana)
estado = QLabel("Edita la columna Ajuste o prueba el menú de Excel.")

datos = [
    [101, "Ana", "Norte", "Andina", 150000, 0],
    [102, "Juan", "Sur", "Horizonte", 200000, -15000],
    [103, "Diana", "Sur", "Andina", 120000, 5000],
    [104, "Luis", "Centro", "Andina", 90000, 0],
]
columnas = [
    ColumnDef("id", "Código", is_key=True),
    ColumnDef("asesor", "Asesor"),
    ColumnDef("region", "Regional"),
    ColumnDef("empresa", "Empresa"),
    ColumnDef("comision", "Comisión", type="number", format="$ #,##0", summary="sum"),
    ColumnDef("ajuste", "Ajuste", type="number", format="$ #,##0", summary="sum",
              editable=True, required=True,
              validator=lambda v, fila: "El descuento supera la comisión"
              if v < -fila["comision"] else None),
]
grid = PowerGrid(
    columnas, [fila.copy() for fila in datos],
    editable=True, track_changes=True, summary=True, frozen_count=2,
    conditional_rules=[ConditionalRule("descuento", "ajuste", "lt", 0,
        ConditionalStyle("#b42337", "#ffe7e9", bold=True))],
    grouping=GroupConfig(["region"], subtotals={"comision": "sum", "ajuste": "sum"}),
    header_config=HeaderConfig([
        HeaderGroup("equipo", "Equipo", ["id", "asesor"]),
        HeaderGroup("ubicacion", "Asignación", ["region", "empresa"]),
        HeaderGroup("pago", "Liquidación", ["comision", "ajuste"]),
    ]),
    paging=PagingConfig(mode="paged", page_size=2, page_sizes=(2, 4)),
    excel_config=ExcelExportConfig(sheet_name="Comisiones"),
)
layout.addWidget(grid)
layout.addWidget(estado)
grid.validationFailed.connect(
    lambda clave, columna, valor, mensaje: estado.setText(f"{clave} · {mensaje}"))
grid.changesChanged.connect(
    lambda filas, celdas: estado.setText(f"Pendientes: {filas} filas y {celdas} celdas"))
grid.exportFailed.connect(estado.setText)

def revisar():
    if grid.validate_all():
        estado.setText(str(grid.get_changes()) or "Sin cambios")
    else:
        estado.setText("Corrige los valores inválidos antes de guardar.")

for texto, accion in [("Revisar cambios", revisar), ("Deshacer", grid.revert_changes)]:
    boton = QPushButton(texto)
    boton.clicked.connect(accion)
    layout.addWidget(boton)

ventana.resize(1050, 560)
ventana.show()
sys.exit(app.exec())
```

<a id="pruebas"></a>
## 3. Qué comprobar antes de integrarlo

1. **Edición.** Cambia el ajuste de Juan a -20000. El campo se resalta y el contador cambia.
   Prueba -250000 para activar el validador. Deshaz los cambios antes de comparar totales.
2. **Páginas.** La primera contiene dos asesores y $350.000 en comisiones. En el menú,
   elige **Resumir total filtrado**. Las cuatro filas suman $560.000 y los ajustes, -$10.000.
3. **Agrupación.** Elige cuatro filas por página y contrae Norte. Los dos asesores del Sur
   deben seguir bajo Sur. Sus comisiones suman $320.000. Vuelve a expandir los grupos.
4. **Exportación.** Elige **Opciones de Excel → Todos los filtrados** y luego
   **Exportar tabla a Excel**. Revisa los dos niveles de encabezado, las dos columnas
   congeladas y el total. El alcance de Excel es independiente del resumen en pantalla.
5. **Tema.** Añade `grid.set_style("dark")` antes de `ventana.show()` y vuelve a exportar.
   Un color definido explícitamente en una regla se conserva al cambiar de tema.
6. **Persistencia.** El ejemplo solo revisa cambios. En tu aplicación, escribe los datos
   en una transacción y llama a `grid.accept_changes()` cuando el servicio confirme el éxito.
   Si falla, conserva los cambios pendientes para reintentar. Usa la clave de la fila.

### Guardar una vista del ejemplo

Inserta este bloque después de crear `grid` para probar el recorrido completo en memoria.
En producción, guarda el JSON por usuario y pantalla en tu propio almacenamiento.

```python
grid.set_filter("region", "eq", "Sur")
vista = grid.create_view("Mi regional", default=True)
vista["id"] = "comisiones-sur"
texto = grid.view_to_json(vista)
grid.clear_filters()
grid.set_views([grid.view_from_json(texto)])
grid.apply_default_view()
```

### Elegir una estrategia de carga

- Si ya tienes los registros en memoria, la paginación local permite navegar sin consultar el servidor.
- Si tu aplicación obtiene datos de una base grande, utiliza un proveedor externo con
  orden estable y clave única. Aplica los filtros antes de paginar. Los ejemplos de PG-07 y
  PG-08 muestran cómo entregar bloques para navegar y exportar por separado.
- Si el usuario necesita desplazar la tabla sin cambiar de página, prueba `infinite`.
  Con `load_more` decide cuándo añadir otro bloque. Ambos acumulan registros en memoria.

### Recursos del proyecto

La [Gallery](https://github.com/Haeppy28/HaeppyComplements/tree/v2.1.0/gallery)
y los [ejemplos](https://github.com/Haeppy28/HaeppyComplements/tree/v2.1.0/examples/powergrid_examples)
están en el repositorio. Desde su raíz ejecuta `python gallery/main.py --pg08`.
Cambia el número de `--pg01` a `--pg08` para abrir cada demostración.
El [manual general](https://github.com/Haeppy28/HaeppyComplements/blob/v2.1.0/docs/powergrid_manual.md)
también cubre filtros, selección de columnas, subtablas y portapapeles.

<a id="referencia"></a>
## 4. Referencia de las ocho mejoras

Las secciones siguientes reúnen la referencia de la versión 2.1.0 para consultarla sin conexión.
Los ejemplos son independientes. Las funciones de consulta y persistencia dependen de tu aplicación.

## PG-01

### Edición y seguimiento

Activa `editable=True` en la tabla y en cada columna que admita editor.
Las casillas usan `checkable`. El seguimiento es opcional y comienza al
crear la tabla con `track_changes=True`. Las filas mutables recibidas se
actualizan en cada edición válida, incluso antes de confirmar. Si necesitas
aislar los datos de tu aplicación, entrega copias de las filas.

```python
from haeppycomplements.powergrid import ColumnDef, PowerGrid

# Dentro de una aplicación con QApplication.
grid = PowerGrid([
    ColumnDef("id", "Código", is_key=True),
    ColumnDef("salary", "Salario", type="number"),
    ColumnDef("amount", "Deducción", type="number", editable=True,
              required=True, minimum=0, editable_if=lambda row: row["salary"] > 0,
              validator=lambda v, row: "Excede el salario" if v > row["salary"] else None),
], [{"id": 42, "salary": 2500000, "amount": 50000}],
    editable=True, track_changes=True)

grid.validationFailed.connect(lambda key, col, value, msg: print(key, col, value, msg))
grid.changesChanged.connect(lambda rows, cells: print(rows, cells))
```

Con seguimiento, usa una columna `is_key=True` única, no nula y con valores
hashables. Esa columna queda protegida. Sin ella, `grid.model.row_key(i)`
devuelve un identificador entero estable hasta la siguiente carga. Usa claves,
no posiciones visibles, incluso al filtrar y ordenar. Sin seguimiento y sin
clave explícita se utiliza el índice de origen.

| Consulta | Resultado |
|---|---|
| `has_changes()` | Hay celdas pendientes |
| `changed_rows()` | Lista de registros actuales modificados |
| `changed_cells()` | Lista de pares (clave, columna) |
| `get_changes()` | Lista de `CellChange(row_key, column, original_value, current_value)` |
| `is_row_modified(key)`, `is_cell_modified(key, column)` | Indicadores booleanos |
| `original_row(key)` | Diccionario con los valores iniciales de las columnas definidas |
| `original_value(key, column)`, `current_value(key, column)` | Valor base y valor del modelo |

Solo se registra el primer valor anterior de cada celda. Volver a él elimina
su marca. Las ediciones deben pasar por el modelo para emitir señales.
`add_row` incorpora una fila limpia y `remove_row` elimina su historial.
`set_rows` reemplaza la base y limpia errores y cambios. Estas operaciones
no generan altas o bajas pendientes.

### Validación

- `required` rechaza ausencias y textos en blanco. Cero es válido.
- `minimum` y `maximum` son inclusivos. `max_length` limita caracteres.
- `editable_if(row)` recibe un diccionario y devuelve si se permite editar.
- `validator(value, row)` recibe el valor convertido y una copia de las
  columnas con el candidato incorporado. Devuelve un mensaje o `False`
  si falla, y `None` o `True` si pasa. `error_message` reemplaza el mensaje.
- `validate_on_edit=True` valida la celda editada antes de almacenarla.
  Con `False` se aplazan las reglas, pero se exige una conversión válida.
  Valida toda la fila si un cambio puede invalidar otras columnas.
- `validate_cell(key, column)`, `validate_row(key)` y `validate_all()`
  devuelven un booleano y actualizan errores. La última incluye filas ocultas.
  Los intentos rechazados permanecen consultables hasta corregirlos o limpiarlos.
- `has_errors()`, `cell_error(key, column)` y `get_errors()` consultan errores.
  Cada `ValidationError(row_key, column, value, code, message)` incluye el intento
  rechazado. Los códigos son `required`, `type`, `minimum`, `maximum`,
  `max_length` y `custom`. `clear_errors()` descarta esos avisos e intentos.
  No modifica los datos almacenados.

### Confirmación y reversión

La aplicación decide cuándo persistir. Ejecuta `validate_all()` antes de
guardar. Si devuelve verdadero, envía `get_changes()` a tu servicio y llama
a `accept_changes()` solo cuando confirme el éxito. También puedes confirmar
una fila con `accept_row(key)`. Confirmar actualiza la referencia local sin
validar ni escribir en una base de datos.

Usa `revert_cell(key, column)`, `revert_row(key)` o `revert_changes()` para
restaurar el valor base y limpiar los errores del ámbito correspondiente.

### Señales

| Señal | Argumentos |
|---|---|
| `cellChanged` | clave, columna, valor anterior, valor nuevo |
| `rowModified` | clave, estado de modificación al cambiar de estado |
| `changesChanged` | cantidad de filas y cantidad de celdas pendientes |
| `validationFailed` | clave, columna, intento, mensaje |
| `validationCleared` | clave, columna |
| `errorsChanged` | cantidad actual de errores |
| `changesAccepted`, `changesReverted` | lista de claves afectadas |

La galería muestra una comisión rechazada de 110 % sobre una base válida de
4 %. Los cálculos y Excel usan el 4 %. El editor de la galería interpreta
`6` como 6 %. El modelo de PowerGrid usa la fracción `0.06` y el editor
numérico estándar trabaja con ese valor sin escalar.

## PG-02

### Formato condicional

El parámetro opcional `conditional_rules` recibe una secuencia de reglas.
Sin reglas, PowerGrid usa su pintado habitual. Las reglas se aplican sobre
los valores del modelo antes del formato de presentación. No cambian los
registros, los resultados de cálculo ni el archivo de Excel.

```python
from haeppycomplements.powergrid import (
    ColumnDef, ConditionalRule, ConditionalStyle, PowerGrid,
)

# Con una QApplication activa.
grid = PowerGrid(
    [ColumnDef("name", "Asesor", is_key=True),
     ColumnDef("goal", "Meta", type="number"),
     ColumnDef("sales", "Ventas", type="number", editable=True)],
    [["Ana", 100, 110], ["Luis", 100, 72]],
    editable=True,
    conditional_rules=[
        ConditionalRule("below", "sales", "lt", compare_column="goal",
                        target="row", style=ConditionalStyle(background="#fff2d6")),
        ConditionalRule("critical", "sales", "custom", priority=10,
                        condition=lambda value, row: value < row["goal"] * 0.8,
                        style=ConditionalStyle(foreground="#b42337", bold=True)),
    ],
)
```

La fila de Luis recibe un fondo amarillo y sus ventas se destacan en rojo.
Si editas la cifra a 100, ambas condiciones dejan de cumplirse. Con el formato
de porcentaje `0.00 %`, compara contra `0.8` para representar el 80 %.
Utiliza valores de referencia compatibles con los tipos de tus registros.

### Configuración

Cada `ConditionalRule` tiene un `name` único, una clave `column` y un
`operator`. Configura un valor fijo mediante `value` o una segunda columna
mediante `compare_column`. En una regla de fila la columna sigue siendo el
origen de la comparación.

| Operador | Criterio |
|---|---|
| `eq`, `ne` | Igual o distinto, admite comparar columnas |
| `lt`, `le`, `gt`, `ge` | Menor, menor o igual, mayor, mayor o igual. Admiten comparar columnas |
| `between` | Par de límites en orden ascendente, ambos incluidos |
| `contains` | Subcadena sin distinguir mayúsculas |
| `in` | Pertenencia a una colección de valores |
| `empty`, `not_empty` | Ausencia o presencia. Son vacíos `None` y el texto en blanco |
| `custom` | `condition(value, row)` devuelve un booleano. Recibe el valor y un diccionario de columnas |

Las funciones personalizadas se ejecutan durante el pintado o las consultas.
Deben ser rápidas y sin efectos secundarios. Si una falla, se omite su
coincidencia y se emite `ruleEvaluationError(name, row_key, message)`.

Usa `target="cell"` (predeterminado) o `target="row"`. Una regla con
`enabled=False` queda inactiva. El orden de evaluación es de mayor a menor
`priority` (0 por defecto). En empate se respeta el orden de registro.
La primera regla coincidente que defina una propiedad gana para esa propiedad.
Las demás pueden aportar propiedades distintas, salvo que una coincidencia
con `stop_if_true=True` detenga la evaluación de la celda.

`ConditionalStyle` admite `foreground`, `background` (colores de Qt como
`"#123456"`), `bold`, `italic`, `underline` y `strikeout`. El valor `None`
deja la propiedad disponible para la siguiente regla, la columna o el tema.
La selección tiene prioridad visual. Los colores explícitos se conservan al
cambiar de tema. Escoge pares legibles de fondo y texto para ambos temas.

### Cambios y consultas en ejecución

| Método | Resultado |
|---|---|
| `get_rules()`, `get_rule(name)` | Lista en orden de registro o regla por nombre |
| `set_rules(rules)`, `add_rule(rule)` | Reemplaza el conjunto o agrega una regla. Una configuración inválida conserva el conjunto previo |
| `update_rule(name, **changes)` | Reemplaza propiedades de una regla sin alterar su posición |
| `disable_rule(name)`, `enable_rule(name)` | Desactiva o activa la regla |
| `remove_rule(name)`, `clear_rules()` | Elimina una regla o todas |
| `refresh_rules()` | Solicita repintar cuando cambia un dato externo de una función |
| `matched_rules(key, column)` | Reglas coincidentes en orden de prioridad hasta el primer corte incluido |
| `matching_rows(name, visible_only=True)` | Registros que cumplen esa regla activa, independientemente de otras prioridades. Por defecto se usa el orden filtrado, con `False` se recorre el origen completo |

`rulesChanged()` indica un cambio de configuración. La señal
`ruleEnabledChanged(name, enabled)` informa cambios de activación.
Una edición o reversión actualiza la presentación automáticamente.
Las consultas por registro usan la clave de la fila, no su posición visual.

```python
grid.update_rule("critical", condition=lambda value, row: value < row["goal"] * 0.9)
print(grid.matching_rows("below"))
print([r.name for r in grid.matched_rules("Luis", "sales")])
grid.disable_rule("critical")
```

Ejecuta `python gallery/main.py --pg02` desde la raíz del repositorio.
Los controles y los recuentos de la demostración pertenecen a la galería.

## PG-03

### Vistas de usuario

La aplicación proporciona los nombres y los identificadores, controla los permisos
y almacena las vistas por usuario y pantalla. PowerGrid recibe los datos por código.
La barra **Mis vistas** y sus diálogos pertenecen al ejemplo de la galería.

```python
from haeppycomplements.powergrid import ColumnDef, PowerGrid

# Con una QApplication activa
grid = PowerGrid([ColumnDef("name", "Asesor"), ColumnDef("region", "Regional")],
                 [["Ana", "Norte"], ["Luis", "Sur"]])
grid.set_filter("region", "eq", "Norte")
vista = grid.create_view("Regional Norte", default=True)

# La aplicación asigna el ID. Puede proceder de una inserción en su base de datos.
vista["id"] = 15
texto = grid.view_to_json(vista)

# Al abrir la pantalla, recuperar todas las vistas de este usuario y esta tabla.
grid.set_views([grid.view_from_json(texto)])
grid.apply_default_view()
assert grid.current_view_id() == 15
assert grid.visible_rows() == [["Ana", "Norte"]]
```

### Contrato de datos

El tipo público `PowerView` es un diccionario. `create_view(name, default=False)`
devuelve un borrador independiente con `id=None`, `name`, `default` y `state`.
Crear un borrador no lo incorpora a la colección. Para registrarlo, asigna un
`ViewId` (entero o cadena no vacía) y entrega la colección completa a
`set_views()`. La aplicación puede almacenar el diccionario directamente o
convertirlo mediante `view_to_json(view)` y `view_from_json(text)`.

Los nombres se recortan y se comparan sin distinguir mayúsculas. Los ID deben
ser únicos. Se admite como máximo una vista predeterminada. `validate_view(view)`
comprueba un borrador o vista individual y devuelve un booleano. `set_views`
verifica además la colección antes de sustituir la anterior. Cargarla no aplica
una vista ni cambia la tabla automáticamente.

El estado contiene columnas en orden visual, visibilidad, anchos, ordenamiento,
resúmenes y visibilidad de los filtros y de la barra de resúmenes. En v3,
`filters` asocia cada clave de columna con estos campos:

| Campo | Contenido |
|---|---|
| `operator`, `text` | Operador y texto del encabezado, incluidos números y periodos de fecha |
| `values` | Lista de valores de presentación seleccionados, incluidas fechas. `null` omite el filtro, `[]` no admite ningún valor |
| `checkbox` | `true` para marcadas, `false` para desmarcadas y `null` para todas |

Los filtros por valores usan el formato mostrado. Si se cambia el formato de
fecha o número, verifica que los textos seleccionados sigan coincidiendo.
No se copian filas, cambios de datos ni funciones de formato al JSON. Los filtros
pueden contener información del usuario. La aplicación decide dónde guardarla.

### Operaciones y persistencia

| Método | Comportamiento |
|---|---|
| `get_views()`, `get_view(id)` | Devuelven copias independientes de la colección o una vista |
| `current_view()`, `current_view_id()` | Vista registrada activa y su ID. Sin vista activa devuelven `None` |
| `apply_view(id)` | Aplica la vista elegida y establece la referencia para detectar cambios |
| `set_default_view(id)`, `apply_default_view()` | Designa o aplica la predeterminada. Si no hay una, aplicar restaura el diseño inicial |
| `has_view_changes()` | Detecta cambios de configuración. Ignora el ajuste automático de anchos flexibles |
| `update_view(id)` | Sustituye el estado en memoria por la configuración actual y devuelve la vista actualizada |
| `rename_view(id, name)` | Cambia el nombre y devuelve una copia actualizada |
| `remove_view(id)` | Retira la vista en memoria. Si estaba activa, restaura el diseño inicial |
| `revert_view()` | Reaplica la vista activa o vuelve al diseño inicial |
| `reset_view()` | Recupera la configuración del constructor y deja la tabla sin vista activa |

Los cambios de la colección son locales. Para persistir después de una operación,
guarda `grid.get_views()` en la aplicación. Si prefieres confirmar primero la
escritura externa, obtén una copia mediante `get_view(id)`, sustituye su campo
`state` por `grid.save_state(include_filters=True)` y actualiza la colección
con `set_views` y `apply_view` tras confirmar la escritura.

Antes de cambiar de vista, la aplicación puede consultar `has_view_changes()`
y ofrecer guardar o descartar la configuración. Las ediciones de PG-01 se
consultan por separado mediante `has_changes()`. Permanecen en el modelo al
cambiar de vista, incluso si los filtros ocultan esos registros. Las reglas
de PG-02 permanecen activas.

### Compatibilidad y señales

`restore_state(state)` conserva su comportamiento tolerante. Restaurar un
estado v2 directamente no cambia los filtros actuales. Al aplicar una vista
con nombre en v2, los filtros se restablecen para no arrastrar los de la
vista anterior. Al aplicar vistas se ignoran las columnas eliminadas y las
nuevas toman la configuración inicial.

- `viewsChanged()`, `viewUpdated(view)`, `viewRenamed(id, name)` y
  `viewRemoved(id)` informan de cambios en la colección.
- `viewApplied(id)`, `defaultViewChanged(id)` y `viewReset()` informan de la
  selección, el cambio de predeterminada y el restablecimiento.
- `viewDirtyChanged(bool)` se emite al cambiar entre configuración limpia y
  modificada. La señal existente `stateChanged` sigue enviando estados v2.
- `viewError(id, message)` comunica errores de las operaciones con vistas.
  Captura `KeyError`, `TypeError` o `ValueError` en el código que las invoca.

Ejecuta `python gallery/main.py --pg03` para probar la barra de vistas temporal.
El archivo [demo_views_json.py](https://github.com/Haeppy28/HaeppyComplements/blob/v2.1.0/examples/powergrid_examples/demo_views_json.py)
muestra cómo guardar y recuperar una configuración entre sesiones.

## PG-04

### Agrupar por una o varias columnas

```python
from haeppycomplements.powergrid import ColumnDef, GroupConfig, GroupLevel, PowerGrid

# Con una QApplication activa
grid = PowerGrid(
    [ColumnDef("name", "Asesor", summary="count", width=185),
     ColumnDef("region", "Regional", width=140),
     ColumnDef("company", "Empresa", width=140),
     ColumnDef("sales", "Ventas", type="number", format="$ #,##0",
               summary="sum", editable=True, stretch=True)],
    [["Juan", "Sur", "Horizonte", 3400000],
     ["Diana", "Sur", "Andina", 2400000],
     ["Ana", "Norte", "Andina", 3450000]],
    editable=True, summary=True,
    grouping=GroupConfig(
        levels=["region", GroupLevel("company", order="asc")],
        subtotals={"sales": "sum"},
    ),
)
grid.collapse_group(("Norte",))
assert grid.group_subtotal(("Sur",), "sales") == 5800000
assert grid.group_row_count(("Sur", "Andina")) == 1
```

Cada ruta es una tupla de valores del modelo, desde la raíz hasta el grupo.
La coma en `("Sur",)` indica una tupla de un elemento. El primer nivel es 0.
Las empresas con el mismo nombre bajo regionales diferentes son independientes.

### Configuración

- `grouping=None` mantiene la tabla plana. `GroupConfig(levels=...)` acepta
  claves de columnas o instancias de `GroupLevel` sin repetir claves.
- `expanded=True`, `show_count=True`, `show_subtotals=True` y
  `subtotal_position="header"` son los valores generales. Cada nivel
  puede redefinirlos. Las otras posiciones son `"footer"` y `"both"`.
  Al contraer se ocultan los detalles y el pie.
- `show_group_columns=False` oculta las columnas agrupadas que permitan
  ocultación. `indent=18` controla la sangría en píxeles.
- `GroupLevel(column, order="source")` mantiene el orden de primera aparición
  de cada valor en el origen completo. Usa `"asc"` o `"desc"` para ordenar
  los grupos por valor. El ordenamiento de PowerGrid se aplica a los detalles.
- `title` agrega un prefijo al valor. `empty_text` representa valores vacíos.
  `label_formatter(info)` devuelve el título del grupo y `count_formatter(n)`
  de la configuración general personaliza el contador.
- Los parámetros `expanded_icon` y `collapsed_icon` aceptan objetos `QIcon`.
  Sin iconos se utiliza `>` y se gira hacia abajo al expandir.
- `GroupStyle` admite `background`, `foreground`, `icon_color`, `count_color`,
  `subtotal_color`, `bold`, `italic`, `font_size`, `height` y `border_color`.
  Un estilo de nivel sustituye al general. La galería muestra controles
  opcionales que pertenecen a la aplicación.

### Subtotales y resumen general

`subtotals` asocia columnas a operaciones. Las operaciones disponibles según
el tipo son `count`, `distinct`, `sum`, `avg`, `min` y `max`. Un mapa en
`GroupLevel` sustituye al mapa general. Cada operación trabaja sobre los
registros filtrados del grupo, incluidos los de sus descendientes. La barra
nativa se configura por separado con `summary=True` y `ColumnDef.summary`.
Contraer grupos no cambia los importes. Los filtros sí los recalculan.

Una operación personalizada recibe los objetos de fila originales del grupo
y devuelve el valor sin formato. Evita modificar esos objetos. Para registros
de tipo diccionario y una columna numérica `ratio` con formato `0.00 %`:

```python
def cumplimiento(rows):
    meta = sum(row["goal"] for row in rows)
    return sum(row["sales"] for row in rows) / meta if meta else None

grid.register_subtotal("cumplimiento", cumplimiento)
grid.set_subtotal("ratio", cumplimiento)
```

La presentación usa el formato de la columna. Un fallo de la función deja
el resultado en `None`, muestra un guion y emite `groupCalculationError`.
Para aplicar formato condicional solo al subtotal usa una regla de PG-02
con `target="subtotal"`. El predicado personalizado recibe el valor y el
diccionario de subtotales del grupo.

### Métodos públicos

| Métodos | Función |
|---|---|
| `set_grouping(config)`, `get_grouping()` | Sustituir o consultar la configuración |
| `group_by(columns)`, `clear_grouping()` | Agrupar por clave o lista de claves, o volver a la tabla plana |
| `is_grouped()`, `group_columns()`, `refresh_groups()` | Comprobar, consultar niveles o recalcular la jerarquía |
| `expand_group(path)`, `collapse_group(path)`, `toggle_group(path)` | Cambiar la expansión de una ruta |
| `expand_level(level)`, `collapse_level(level)` | Cambiar un nivel por índice |
| `expand_all_groups()`, `collapse_all_groups()` | Cambiar todos los grupos del conjunto filtrado |
| `is_group_expanded(path)`, `expanded_groups()` | Consultar expansión y rutas expandidas |
| `get_groups()`, `get_group(path)`, `group_children(path)` | Consultar raíces, un grupo o sus hijos directos |
| `group_rows(path)`, `group_row_count(path)` | Registros y cantidad del grupo |
| `group_subtotals(path)`, `group_subtotal(path, column)` | Resultados sin formato |
| `set_subtotal(column, operation)`, `remove_subtotal(column)` | Cambiar las operaciones generales |
| `set_subtotals_visible(visible)`, `set_subtotal_position(position)` | Configurar la presentación general |
| `visible_detail_count()` | Número de registros desplegados |

`GroupInfo` expone `path`, `level`, `column`, `value`, `count`, `expanded`,
`subtotals`, `parent_path` y `has_children`. Una ruta inexistente puede
producir `KeyError` si el grupo ya no está entre los registros filtrados.

### Integración, señales y vistas

`grid.proxy` sigue representando los datos filtrados. Con grupos,
`grid.table_view.model()` contiene también encabezados y pies sin registro
asociado. Para seleccionar por identidad usa `select_key`, que expande
los ancestros necesarios. `visible_rows()` y `visible_row_count()` incluyen
los registros contraídos. El portapapeles y la llamada clásica a Excel exportan los detalles.
La [exportación avanzada](#pg-08) conserva la agrupación y la expansión.

Las señales disponibles son `groupingChanged(config)`, `groupExpanded(path)`,
`groupCollapsed(path)`, `groupClicked(info)`, `groupDoubleClicked(info)`,
`groupsRefreshed()`, `subtotalsChanged(operations)` y
`groupCalculationError(path, column, message)`.

`save_state()` conserva v2. `save_state(include_filters=True)` y las vistas
de PG-03 sin columnas congeladas usan v3 sin agrupación y v4 cuando hay grupos. El estado v4 guarda
niveles, orden, visibilidad, operaciones, posición de subtotales y excepciones
al estado de expansión inicial. La aplicación suministra los estilos, iconos
y funciones. Para reutilizar cálculos entre sesiones, registra cada función
con el mismo identificador antes de guardar y antes de aplicar la vista en la
nueva tabla. Sin registro explícito se utiliza un identificador local a la
instancia. Si falta la función, la aplicación de la vista se rechaza.

Ejecuta `python gallery/main.py --pg04` o consulta
[la demostración simple](https://github.com/Haeppy28/HaeppyComplements/blob/v2.1.0/examples/powergrid_examples/demo_groups.py) y
[el ejemplo multinivel](https://github.com/Haeppy28/HaeppyComplements/blob/v2.1.0/examples/powergrid_examples/demo_groups_advanced.py).

<a id="pg-05"></a>
## PG-05 · Columnas congeladas

```python
from haeppycomplements.powergrid import ColumnDef, PowerGrid

grid = PowerGrid([ColumnDef(k) for k in ("asesor", "regional", "ventas", "pago")],
                 frozen_count=1, freeze_menu=True)
grid.frozenColumnsChanged.connect(print)
if grid.can_freeze_until("regional"):
    grid.freeze_until("regional")
```

La congelación empieza por la izquierda y sigue el orden visual de las
columnas visibles. `set_frozen_count(n)` acepta enteros no negativos y reduce
la cantidad si hace falta reservar al menos una columna desplazable y 160 px
para la zona móvil. Al estrechar la tabla puede reducirse la cantidad fijada.
Antes de mostrar la tabla solo se verifica el número de columnas. Para elegir
otra columna inicial, descongela, mueve las columnas y vuelve a congelar.

- `frozen_columns()` devuelve las claves visibles fijas en orden.
- `frozen_count()` devuelve su cantidad. El valor inicial es cero.
- `is_column_frozen(key)` consulta una columna.
- `freeze_until(key)` incluye la columna indicada. Una clave desconocida
  produce `KeyError`. Si está oculta o no cabe, produce `ValueError`.
- `unfreeze_columns()` libera todas las columnas.
- `frozenColumnsChanged` entrega la lista de claves cuando cambia.
- `freeze_menu=False` omite las dos acciones del menú del encabezado.

El selector y los botones de desplazamiento pertenecen a la Gallery.
El desplegable general, la selección, los filtros, el resumen y la
exportación operan sobre la tabla completa. Se puede arrastrar un encabezado
dentro de cada zona y redimensionar desde su borde derecho.

`save_state()` mantiene el formato v2. Las vistas de usuario y
`save_state(include_filters=True)` guardan el orden y `frozen_count` en v5
cuando hay columnas congeladas sin encabezados multinivel, incluyendo `grouping` si hay agrupación.
Al aplicar una vista de usuario anterior se quita la congelación.

Los temas claro y oscuro incluyen barras de 10 px con un indicador de 6 px
y radio de 3 px. Para personalizar la apariencia usa
`grid.set_tokens({"scrollbar_handle": "#bfccdd", "scrollbar_hover": "#8195ae", "frozen_divider": "#6a9df6"})`.

<a id="pg-06"></a>
## PG-06 · Encabezados multinivel

Ejecuta `python gallery/main.py --pg06`. Selecciona **3** en **Niveles** y
pulsa **Final**. Verás **Liquidación** sobre **Ingresos** y **Pago**.
Los títulos individuales conservan su ordenamiento, menú contextual,
redimensionamiento y filtros. El selector de niveles pertenece a la Gallery.

### Definir la jerarquía

```python
from haeppycomplements.powergrid import (
    ColumnDef, HeaderConfig, HeaderGroup, HeaderStyle, PowerGrid,
)

config = HeaderConfig([
    HeaderGroup("month", "Liquidación mensual", children=[
        HeaderGroup("team", "Equipo", ["id", "name"]),
        HeaderGroup("income", "Ingresos", ["fee", "bonus"],
                    tooltip="Ingresos del periodo"),
    ]),
], heights={1: 34, 2: 29}, styles={1: HeaderStyle(bold=True)})

grid = PowerGrid([
    ColumnDef("id", "Código"), ColumnDef("name", "Asesor"),
    ColumnDef("fee", "Comisión", type="number"),
    ColumnDef("bonus", "Bono", type="number"),
], header_config=config, frozen_count=2)
```

Cada `HeaderGroup` tiene una clave única, título y columnas o subgrupos.
Una columna se asigna una sola vez. Las rutas se construyen a partir de sus
ancestros. Las columnas sin asignar mantienen el título individual y dejan
vacíos los niveles superiores. Las claves inexistentes, grupos vacíos y
asignaciones duplicadas producen `ValueError` antes de sustituir la configuración.

Al mover una columna, su ruta se conserva. Cada tramo contiguo muestra su
propio título. Si atraviesa el separador de congelación, se dibuja un tramo
en cada zona. Ocultar la última columna de un grupo oculta su título.
Los títulos se acortan al faltar espacio. Al pasar el puntero se muestra
`tooltip` o, en su ausencia, el título completo.

### Cambiar la presentación

- `set_header_config(config)`, `get_header_config()` y `clear_header_config()`
  instalan, consultan y quitan la configuración. Las consultas entregan copias.
- `get_header_group("income")` devuelve el grupo. `header_path("fee")`
  devuelve `("month", "income")`. Para una columna sin grupo devuelve `()`.
- `set_header_levels(n)` incluye los títulos individuales en el recuento.
  El valor 1 deja únicamente esos títulos. El 2 añade el nivel inferior de
  grupos. El máximo es la profundidad del árbol más uno. Por defecto se
  muestran todos. `header_levels()` informa del número visible.
- `set_header_groups_visible(False)` oculta las bandas sin perder el número
  configurado. Usa `True` para recuperarlo y `header_groups_visible()` para
  consultar si se muestran. Elegir otro número de niveles reactiva las bandas.
- `set_header_level_height(1, 34)` ajusta la banda superior a 34 px. Los
  índices de `heights` y `styles` comienzan en 1 desde arriba. Cada banda
  mide 29 px por defecto. El título individual conserva su propia altura.
- `set_header_title("income", "Devengados")` cambia el texto del grupo.
  `set_header_style("income", HeaderStyle(background="#d1fae5", foreground="#065f46"))`
  sobrescribe las propiedades indicadas del nivel. Usa `None` para retirar
  el estilo específico del grupo.

`HeaderStyle` también admite `font_family`, `font_size` en píxeles, `bold`,
`italic`, `alignment` (`left`, `center` o `right`) y `bottom_border`.
Los temas ofrecen `band_top_bg`, `band_top_alt`, `band_top_text`,
`band_sub_bg`, `band_sub_alt` y `band_sub_text` como colores predeterminados.

### Eventos y vistas de usuario

`headerConfigChanged(config)` entrega la configuración o `None` al retirarla.
`headerLevelsChanged(count)` informa de cambios en el número visible.
`headerGroupClicked(group)` y `headerGroupDoubleClicked(group)` entregan un
`HeaderGroup`. `headerGroupContextRequested(group, global_pos)` permite que
la aplicación abra su propio menú en las coordenadas globales recibidas.

Con encabezados configurados, las vistas de usuario y
`save_state(include_filters=True)` usan v6. El campo `headers` contiene
`levels` y `visible`. Se conservan los filtros, la agrupación y la
congelación cuando corresponde. La aplicación suministra la jerarquía,
los textos y los estilos. Si el árbol es ahora menos profundo, se aplica
el máximo disponible. Si no hay jerarquía, se ignoran las preferencias
de encabezados. Una vista anterior utiliza la configuración inicial de
la tabla. `save_state()` mantiene v2. La [exportación avanzada](#pg-08) combina los encabezados visibles por nivel.

Ejemplos ejecutables de [dos niveles](https://github.com/Haeppy28/HaeppyComplements/blob/v2.1.0/examples/powergrid_examples/demo_headers.py)
y [tres niveles con estilos y eventos](https://github.com/Haeppy28/HaeppyComplements/blob/v2.1.0/examples/powergrid_examples/demo_headers_advanced.py).

<a id="pg-07"></a>
## PG-07 · Paginación y carga diferida

Ejecuta `python gallery/main.py --pg07` para recorrer 247 registros de
prueba. La última página de tamaño 10 tiene siete filas. En **Propiedades**
puedes simular un fallo en la siguiente solicitud y probar **Reintentar**.
Los selectores de modo y resumen pertenecen a la Gallery. La barra de
navegación inferior forma parte de PowerGrid y se puede ocultar.

### Datos locales

```python
from haeppycomplements.powergrid import ColumnDef, PagingConfig, PowerGrid

grid = PowerGrid(
    [ColumnDef("id", "Código", is_key=True), ColumnDef("name", "Asesor")],
    [[n, f"Asesor {n}"] for n in range(1, 248)],
    paging=PagingConfig(mode="paged", page_size=10),
)
grid.go_to_page(3)
```

Con `source="local"` se mantienen todos los datos originales en el modelo.
Se filtra y ordena el conjunto completo antes de seleccionar la página.
`rows()` conserva los registros del modelo. `visible_rows()` devuelve
los registros filtrados y ordenados de la página o los bloques cargados.
Para limitar la memoria al tamaño de página utiliza `source="external"`
con `mode="paged"` y un proveedor que solo consulte los datos solicitados.

| Modo | Comportamiento |
|---|---|
| `none` | Predeterminado. PowerGrid tradicional, sin barra de navegación |
| `paged` | Sustituye la página mostrada |
| `infinite` | Acumula bloques al acercarse al final. Completa la ventana si aún no hay desplazamiento |
| `load_more` | Acumula bloques al pulsar **Cargar más** |

El tamaño inicial es 50 y los tamaños ofrecidos son 10, 25, 50 y 100.
Configura `page_size`, `page_sizes` y `load_threshold` (80 px por defecto).
Los modos acumulativos retienen las filas incorporadas hasta reiniciar la
consulta. El límite de la caché solo se aplica a las copias de páginas.

### Proveedor externo

Construye la tabla con el esquema de columnas y conecta los manejadores
antes de solicitar los datos. La aplicación administra la conexión, los
permisos, la persistencia y la ejecución de las consultas. El ejemplo
siguiente muestra el contrato con una función de consulta de la aplicación.

```python
from haeppycomplements.powergrid import (
    ColumnDef, PageCacheConfig, PageError, PageResult, PagingConfig, PowerGrid,
)

def crear_tabla(consultar):
    grid = PowerGrid(
        [ColumnDef("id", "Código", is_key=True), ColumnDef("name", "Asesor")],
        paging=PagingConfig(mode="paged", source="external", page_size=25,
                            cache=PageCacheConfig(enabled=True, max_pages=5, ttl_seconds=60)),
    )

    def atender(req):
        try:
            filas, total = consultar(req)
        except Exception as exc:
            grid.set_page_error(PageError(req.request_id, "No se pudo consultar", str(exc)))
            return
        grid.set_page_result(PageResult(req.request_id, filas, total_rows=total))

    grid.pageRequested.connect(atender)
    grid.reload_data()
    return grid
```

La llamada anterior es síncrona. Para operaciones lentas, ejecuta la
consulta en un trabajador y entrega el resultado o error mediante señales
de Qt o los métodos de respuesta. PowerGrid encola en el hilo de la interfaz
las respuestas recibidas desde otro hilo. No manipules los widgets desde
el trabajador. `auto_load=True` programa la primera solicitud en el siguiente
ciclo de eventos. Por defecto la aplicación inicia la carga.

- `PageRequest` incluye `request_id`, `page` (desde 1), `page_size`, `offset`
  (desde 0), `limit`, `reason`, `context`, `filters`, `sort`, `grouping`,
  `group_operations` y `summaries`. Un `PageFilter` indica `column`,
  `operator`, `text`, `values` y `checkbox`. `PageSort` indica `column` y
  `order` (`asc` o `desc`). Sin orden explícito, `sort` es `None`.
- Aplica filtros y orden global antes de cortar el bloque. Añade una clave
  estable para desempatar. PowerGrid respeta el orden recibido. En SQL
  utiliza identificadores permitidos y valores parametrizados.
- Devuelve `PageResult` con el mismo identificador, las filas y `total_rows`
  o, si se desconoce el total, `has_more`. Los bloques intermedios deben
  tener `limit` registros. Sin total no hay salto a la última página.
- El menú de valores emite `filterValuesRequested` con un `PageRequest`
  cuyo `filter_column` identifica la columna. Se excluyen sus propios filtros.
  Responde con `set_filter_values(req.request_id, valores)` usando textos de
  presentación. Las solicitudes de valores y de registros son independientes.
- `set_page_error(PageError(id, mensaje, detalle))` conserva la página
  anterior ante un fallo de navegación. Usa mensajes aptos para el usuario.
  `retry_request()` genera un identificador nuevo. `cancel_request()`
  invalida la respuesta pendiente y emite `requestCancelled(id)`. Interrumpir
  la operación física corresponde al proveedor. Se ignoran las respuestas
  atrasadas y las ya consumidas.

### Controles y señales

`set_paging(config)`, `get_paging()` y `clear_paging()` administran la
configuración. Para modificarla parcialmente usa `set_page_size(n)`,
`set_paging_mode(mode)`, `set_navigation_visible(bool)` o
`set_summary_scope(scope)`. Las opciones `show_navigation`, `show_page_size`,
`show_record_count`, `show_page_input`, `show_loading` y `show_errors` son
verdaderas inicialmente. Puedes ocultar la barra y usar controles propios.

- Navegación por páginas mediante `first_page()`, `previous_page()`,
  `next_page()`, `last_page()` y `go_to_page(n)`. Usa `load_more()` para
  añadir el siguiente bloque en modos acumulativos.
- `reload_page()` fuerza la recarga de la página actual. En modos acumulativos
  reinicia desde el primer bloque. `reload_data()` vacía la caché y solicita
  el inicio del conjunto.
- `page_info()` entrega un `PageInfo`. También se pueden consultar
  `current_page()`, `page_size()`, `total_pages()`, `total_row_count()`,
  `loaded_row_count()`, `has_next_page()`, `has_previous_page()` e
  `is_loading()`. Los totales desconocidos se representan con `None`.
- Señales de estado disponibles: `pageLoaded(info)`, `pageChanged(n)`,
  `pageSizeChanged(n)`, `pagingModeChanged(mode)`, `loadingChanged(bool)`,
  `pageLoadFailed(error)`, `cacheChanged(info)` y `endReached()`.

### Caché y ediciones

La caché externa está desactivada por defecto. `PageCacheConfig(enabled=True)`
conserva hasta cinco páginas por orden de uso, sin vencimiento temporal.
`max_pages` y `ttl_seconds` limitan capacidad y vigencia. Las opciones
`invalidate_on_filter`, `invalidate_on_sort` e `invalidate_on_page_size`
están activadas inicialmente. Aunque se desactiven, cada criterio produce
una clave diferente. Cambia `context` al cambiar de proveedor, usuario o
empresa. Usa `clear_page_cache()`, `invalidate_page(n)` y `cache_info()`
para consultar o invalidar los datos. Las entradas son copias en memoria.

La edición externa requiere una columna `is_key=True` única, estable y no
nula. Los cambios pendientes y errores sobreviven a la navegación. Usa
`get_changes()` para guardar por clave en la aplicación y `accept_changes()`
solo después de persistir. La aceptación invalida la caché. Puedes revertir
incluso registros que ya no estén en pantalla. Antes de cambiar de proveedor
o salir de la edición externa, confirma o revierte los cambios. Usa
`set_page_result()` para entregar bloques externos. `set_rows()` mantiene su
comportamiento de sustitución completa para tablas locales y tradicionales.

### Resúmenes, agrupaciones y vistas

`summary_scope="current"` calcula sobre la página o filas cargadas.
`"filtered"` usa todo el conjunto filtrado. En modalidad externa, envía
`summaries={"sales": 900000}` y, si hay grupos, por ejemplo
`group_summaries={("Sur", "Andina"): {"sales": 320000}}` en cada respuesta.
Los valores agregados corresponden al estado del proveedor. Si no están
disponibles se muestra un guion en lugar de presentar un subtotal parcial
como global. Los grupos pueden continuar en otra página. El recuento del
encabezado indica los detalles presentes. La copia y la exportación ordinaria
operan sobre los registros visibles recibidos. La exportación completa desde
el proveedor queda prevista para PG-08.

Las vistas completas con paginación usan v7 y guardan solo `mode`,
`page_size` y `summary_scope` dentro de `paging`. El origen y contexto,
la página actual, el contenido de las filas y la caché quedan fuera del JSON.
La restauración comienza en la primera página. Se admiten vistas v2 a v6
y `save_state()` conserva v2.

### Ejemplos ejecutables

- [Datos locales](https://github.com/Haeppy28/HaeppyComplements/blob/v2.1.0/examples/powergrid_examples/demo_paging_local.py)
- [Proveedor externo simulado](https://github.com/Haeppy28/HaeppyComplements/blob/v2.1.0/examples/powergrid_examples/demo_paging_external.py)
- [SQLite en memoria](https://github.com/Haeppy28/HaeppyComplements/blob/v2.1.0/examples/powergrid_examples/demo_paging_sqlite.py)
- [Carga al desplazar o con --manual](https://github.com/Haeppy28/HaeppyComplements/blob/v2.1.0/examples/powergrid_examples/demo_infinite_scroll.py)
- [Caché con vencimiento](https://github.com/Haeppy28/HaeppyComplements/blob/v2.1.0/examples/powergrid_examples/demo_paging_cache.py)
- [Edición entre páginas](https://github.com/Haeppy28/HaeppyComplements/blob/v2.1.0/examples/powergrid_examples/demo_paging_editing.py)

<a id="pg-08"></a>
## PG-08 · Exportación avanzada a Excel

Instala `haeppycomplements[excel]` y ejecuta `python gallery/main.py --pg08`.
En el menú de la esquina superior derecha, abre **Opciones de Excel** y
selecciona el alcance. **Exportar tabla a Excel** pide la ruta, guarda el
libro y lo abre con la aplicación predeterminada. El selector de temas
pertenece a la Gallery. Los cambios del submenú pertenecen a esa tabla.

### Uso desde Python

```python
from haeppycomplements.powergrid import ExcelExportConfig

opciones = ExcelExportConfig(scope="filtered", sheet_name="Comisiones", open_file=False)
ruta = grid.export_excel("comisiones.xlsx", config=opciones)
```

La llamada síncrona devuelve la ruta o `None`. El parámetro explícito
`open_file` tiene prioridad. Sin configuración, la llamada histórica
`grid.export_excel(ruta)` sigue produciendo una hoja plana.
El menú aplica la exportación avanzada de forma predeterminada.
Puedes establecer preferencias con `grid.set_excel_config(opciones)` o
`PowerGrid(..., excel_config=opciones)` y consultarlas con
`grid.get_excel_config()`. Una configuración pasada a una sola llamada
no cambia el menú.

| Opción | Valor inicial | Efecto |
|---|---|---|
| `scope` | `current` | Página actual o filas cargadas. `loaded` incluye los bloques recibidos en carga diferida. `filtered` incluye todos los resultados. |
| `include_multilevel_headers` | `True` | Combina tramos contiguos por nivel y zona congelada. |
| `include_conditional_formatting` | `True` | Traduce comparaciones numéricas sencillas y aplica el resultado visual de reglas personalizadas. |
| `include_groups` | `True` | Conserva la jerarquía y omite los detalles contraídos. Desactivada, exporta los detalles sin agrupar. |
| `include_subtotals` | `True` | Respeta la ubicación y visibilidad de los subtotales. |
| `include_summary` | `True` | Incluye las operaciones de la barra visible sobre el alcance exportado. |
| `freeze_headers`, `freeze_columns` | `True` | Inmoviliza los encabezados y las columnas fijas visibles. |
| `use_theme` | `True` | Usa los tokens activos. Desactivada, utiliza la paleta clara con los estilos explícitos de reglas y grupos. |
| `sheet_name` | `Export` | Nombre válido de Excel de hasta 31 caracteres. |
| `open_file` | `True` | Abre el libro después de guardarlo. |
| `block_size` | `1000` | Tamaño solicitado al proveedor externo. |

El resumen de pantalla y el alcance de Excel se eligen por separado.
La exportación toma columnas visibles, orden, anchos aproximados y valores
aceptados por el modelo. Los textos que empiezan por `=` se guardan como
texto. Excel recalcula sumas, mínimos, máximos y promedios numéricos sobre
los detalles presentes. Si faltan detalles contraídos, hay más de 250 tramos,
o la operación es personalizada, se guarda el valor calculado. Los grupos
contraídos no se pueden desplegar en el libro. Los tokens controlan los
colores y la fuente. Una regla QSS externa arbitraria no se convierte a Excel.

### Procesamiento asíncrono y proveedores

`grid.export_excel_async(ruta, config=opciones)` inicia un trabajo y devuelve
un booleano. Solo se admite uno por tabla. En el menú se usa esta modalidad
para modelos con al menos 2.000 filas y consultas externas completas.
La aplicación puede escuchar `exportStarted(ruta)`, `exportProgress(escritas, total)`,
`exportFinished(ruta)`, `exportFailed(mensaje)` y `exportCancelled()`.
El progreso corresponde a las filas de la hoja después de los encabezados.
Para cancelar usa `grid.cancel_export()`. Se escribe un archivo temporal en la
carpeta de destino y se sustituye el archivo anterior al finalizar con éxito.

Con paginación externa y alcance `filtered`, conecta primero el proveedor.
Se reutilizan `PageRequest`, `PageResult` y `PageError` de PG-07. El siguiente
ejemplo supone que la aplicación implementa `consultar` y devuelve filas y total.

```python
from haeppycomplements.powergrid import PageResult, PageError

def atender(solicitud):
    try:
        filas, total = consultar(solicitud)
        respuesta = PageResult(solicitud.request_id, filas, total_rows=total)
    except Exception as error:
        respuesta = PageError(solicitud.request_id, str(error))
    grid.submit_export_result(respuesta)

grid.exportDataRequested.connect(atender)
grid.export_excel_async("comisiones.xlsx", config=opciones)
```

El proveedor aplica filtros y orden estables y respeta `offset` y `limit`.
La consulta incluye contexto y agrupación, con `reason="export"`.
Cada bloque salvo el último debe estar completo. Si desconoces el total,
indica `has_more`. Puedes responder desde un hilo de trabajo. Evita consultas
bloqueantes en el hilo de la interfaz. Las respuestas antiguas se descartan.
La consulta no modifica la página ni la caché de navegación.

La generación asíncrona ejecuta las funciones de cálculo y formato en el
hilo de trabajo. No accedas a widgets desde esas funciones. A partir de
2.000 registros el escritor emite filas de forma incremental. Los registros
y las estructuras de cálculo se mantienen en memoria para procesar grupos,
filtros y resúmenes. El consumo depende del tamaño del resultado.
