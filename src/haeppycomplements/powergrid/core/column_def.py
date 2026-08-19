"""Definicion de columnas para PowerGrid."""


class ColumnDef:
    """Define una columna de la tabla.

    Args:
        name: Nombre visible de la columna.
        key: Key interna (si no se especifica, = name).
        type: Tipo de dato: "text", "number", "date", "combo", "checkbox", "button".
        width: Ancho inicial en pixeles.
        min_width: Ancho minimo.
        editable: Si la celda es editable.
        checkable: Si una columna type="checkbox" puede marcarse/desmarcarse.
            Con False, las celdas muestran el estado pero no se pueden alternar
            (ni por clic ni con la tecla Espacio) y el header no muestra el
            checkbox de "marcar/desmarcar todo". Default: True.
        visible: Si la columna es visible.
        format: Formato de visualizacion (ej: "#,##0.00", "dd/MM/yyyy").
        summary: Operacion de resumen: "sum", "count", "avg", "min", "max".
        summary_label: Etiqueta personalizada en el resumen.
        filter: True/False o lista de modos de filtro.
        filter_operator: Operador de filtro por defecto para la columna.
            "contains", "not_contains", "=", "!=", ">", "<", ">=", "<=", "between".
            Si no se especifica, se deduce del tipo: texto->"contains", numero->">=", fecha->">=".
        items: Para type="combo": valores del desplegable.
        alignment: "left", "center", "right".
        background: Color fijo o funcion(row) -> color.
        foreground: Color fijo o funcion(row) -> color.
        groupable: Si se puede agrupar por esta columna.
        is_key: True si esta columna es la clave identificadora del registro
            (ej: codigo de un documento). Se usa con el lazy loading de
            subtablas: al expandir una fila, PowerGrid devuelve el valor de
            esta columna (subtableKeyRequested / set_subtable_loader).
            Si ninguna columna tiene is_key=True, se usa el indice de fila.
    """

    def __init__(
        self,
        name,
        key=None,
        type="text",
        width=100,
        min_width=40,
        editable=False,
        checkable=True,
        visible=True,
        format=None,
        summary=None,
        summary_label=None,
        filter=True,
        filter_operator=None,
        items=None,
        alignment="left",
        background=None,
        foreground=None,
        groupable=True,
        is_key=False,
    ):
        self.name = name
        self.key = key if key else name
        self.type = type
        self.width = width
        self.min_width = min_width
        self.editable = editable
        self.checkable = checkable
        self.visible = visible
        self.format = format
        self.summary = summary
        self.summary_label = summary_label if summary_label else name
        self.filter = filter
        self.items = items if items else []
        self.alignment = alignment
        self.background = background
        self.foreground = foreground
        self.groupable = groupable
        self.is_key = is_key
        # Operador por defecto segun tipo
        if filter_operator:
            self.filter_operator = filter_operator
        elif type == "number":
            self.filter_operator = ">="
        elif type == "date":
            self.filter_operator = ">="
        else:
            self.filter_operator = "contains"