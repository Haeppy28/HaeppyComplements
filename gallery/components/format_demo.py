"""PG-09 · Formato personalizado y ordenamiento independiente."""
import re
from functools import partial
from math import isfinite

from PySide6.QtWidgets import QVBoxLayout, QHBoxLayout, QLabel, QPushButton
from haeppycomplements.powergrid import PowerGrid, ColumnDef, ConditionalRule, ConditionalStyle
from haeppycomplements.powergrid.core.formatting import parse_number
from haeppycomplements.powergrid.ui.paging_bar import combo, MUTED


DATA = (
    ("Factura 101", "1,500.50", "Media"),
    ("Devolución 102", "(200.00)", "Alta"),
    ("Factura 103", "10.00", "Baja"),
    ("Ajuste 104", "1.500", "Alta"),
    ("Devolución 105", "(1,200.00)", "Media"),
    ("Factura 106", "2.00", "Baja"),
    ("Factura 107", "1500.50", "Alta"),
    ("Ajuste 108", "-35.25", "Media"),
    ("Factura 109", "1.500,50", "Baja"),
    ("Pendiente 110", "", "Baja"),
)
PRIORITY = {"Alta": 1, "Media": 2, "Baja": 3}


def parse(text, decimal_dot):
    text = (text or "").strip()
    if decimal_dot and re.fullmatch(r"[-+]?\d+\.\d{3}|\(\d+\.\d{3}\)", text):
        return -float(text[1:-1]) if text.startswith("(") else float(text)
    value = parse_number(text)
    return value if value is not None and isfinite(value) else None


def accounting(value):
    return f"({abs(value):,.2f})" if value < 0 else f"{value:,.2f}"


def build_format(window, tabs, page, panel, label):
    window.format_demo = FormatDemo(window, tabs, page, panel, label)


class FormatDemo:
    def __init__(self, window, tabs, page, panel, label):
        self.tabs = tabs
        window.resize(1340, 878)
        self.tabs.addTab(QLabel(
            "Opciones de ColumnDef\n\n"
            "preserve_display     Conserva el texto de origen.\n"
            "display_formatter    Presenta el importe con una función propia.\n"
            "value_parser             Interpreta el texto para cálculos, filtros y orden.\n"
            "sort_key                     Asigna una clave independiente a cada prioridad.\n\n"
            "El selector de 1.500 afecta a los valores con un único punto y tres decimales.\n"
            "Los importes con ambos separadores conservan su interpretación.\n"
            "La edición se prueba en Texto del archivo. En Excel elige Valores de las celdas."), "Propiedades")
        self.tabs.addTab(QLabel(
            "1. Ordena Texto del archivo y después Importe. Compara 2.00 con 10.00.\n\n"
            "2. Interpreta 1.500 como decimal y observa la posición del ajuste 104.\n\n"
            "3. Cambia a Contable y comprueba que la suma se mantiene.\n\n"
            "4. Haz doble clic en Texto del archivo y escribe (450.75).\n\n"
            "5. Ordena Prioridad para ver Alta, Media y Baja.\n\n"
            "6. En Importe, elige el operador < e introduce 0 para ver solo descuentos."), "Ejemplo")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 20, 0, 0)
        layout.setSpacing(14)
        outline = "background:white;border:1px solid #d5dfec;border-radius:9px;"
        card = panel(layout, style=outline)
        heading = QHBoxLayout()
        card.addLayout(heading)
        label(heading, "Movimientos contables", "font-size:20px;font-weight:600;")
        heading.addStretch()
        label(heading, "Mostrar", MUTED)
        self.mode = combo(heading, ["Texto original", "Contable", "Colombiano"], 158)
        heading.addSpacing(12)
        label(heading, "Interpretar 1.500", MUTED)
        self.parser = combo(heading, ["Mil quinientos", "Uno y medio"], 156)
        cols = [
            ColumnDef("doc", "Movimiento", width=192, summary="count", is_key=True),
            ColumnDef("source", "Texto del archivo", width=188, editable=True,
                      alignment="right", validator=self.validate),
            ColumnDef("amount", "Importe", type="number", width=201, summary="sum",
                      preserve_display=True),
            ColumnDef("key", "Valor de orden", type="number", width=181,
                      display_formatter=lambda value: format(value, ".15g")),
            ColumnDef("priority", "Prioridad", width=155, stretch=True,
                      sort_key=PRIORITY.get),
        ]
        negative = ConditionalStyle("#b42337", "#ffe7e9", bold=True)
        self.grid = g = PowerGrid(cols, [], editable=True, summary=True, row_height=36,
            tokens={"font_size":"11pt"}, zebra=False,
            conditional_rules=[ConditionalRule("negative", "amount", "lt", 0, negative)])
        window.grid = g
        card.addWidget(g, 1)
        footer = panel(layout, True, 14, outline)
        self.note = label(footer, "", MUTED)
        footer.addStretch()
        reset = QPushButton("Restablecer ejemplo")
        reset.setStyleSheet("color:#205bc4;background:white;border:1px solid #c5d4e9;"
                            "border-radius:6px;padding:7px 12px;")
        footer.addWidget(reset)
        layout.setStretch(0, 1)
        self.mode.currentIndexChanged.connect(self.reload)
        self.parser.currentIndexChanged.connect(self.reload)
        reset.clicked.connect(self.reset)
        g.model.cellChanged.connect(self.edited)
        g.validationFailed.connect(lambda k, c, v, msg: self.note.setText(msg))
        self.reset()

    def validate(self, value, row):
        if value and parse(value, self.parser.currentIndex()) is None:
            return "Importe inválido. Prueba con 12.50 o (200.00)."

    def reload(self, *_):
        column = self.grid.column_def("amount")
        column.preserve_display = self.mode.currentIndex() == 0
        column.display_formatter = accounting if self.mode.currentIndex() == 1 else None
        parser = partial(parse, decimal_dot=bool(self.parser.currentIndex()))
        column.value_parser = self.grid.column_def("key").value_parser = parser
        self.grid.set_rows([[doc, text, text, text, priority] for doc, text, priority in self.records])
        for i in (2, 3):
            active = self.grid.proxy.get_text_filter(i)
            if active:
                self.grid.set_filter(self.grid.column_keys()[i], active.operator, active.text)
        self.note.setText("Edita Texto del archivo con doble clic. Ordena Importe o Prioridad desde el encabezado.")

    def edited(self, doc, key, old, text):
        if key != "source":
            return
        model = self.grid.model
        i = model.find_row_by_key(doc)
        self.records[i][1] = text or ""
        for col in (2, 3):
            model.setData(model.index(i, col), text)
        self.note.setText(f"{doc}   ·   Se actualizaron la presentación, el orden y el resumen.")

    def reset(self):
        self.records = [list(row) for row in DATA]
        self.grid.clear_filters()
        self.mode.setCurrentIndex(0)
        self.parser.setCurrentIndex(0)
        self.reload()
        self.grid.sort_by("amount", "asc")
