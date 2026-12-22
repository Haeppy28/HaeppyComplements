"""La aplicación decide cómo presentar cambios y errores."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QLabel, QPushButton, QVBoxLayout
from haeppycomplements.powergrid.core.delegates import GridDelegate
from haeppycomplements.powergrid.core.formatting import format_number, parse_number
from haeppycomplements.powergrid import ColumnDef, PowerGrid
from haeppycomplements.powergrid.ui.icons import svg_icon

ROWS = [
    ("Ana López", "Norte", 3500000, .05),
    ("Juan Ruiz", "Sur", 2800000, .05),
    ("Luis Díaz", "Centro", 1200000, .04),
    ("María Pérez", "Norte", 4000000, .04),
    ("Diana Gil", "Sur", 1800000, .05),
    ("Carlos Ríos", "Centro", 2100000, .03),
]


class Marks(GridDelegate):
    def __init__(self, gallery):
        super().__init__(gallery.grid.tokens, gallery.grid.table_view)
        self.gallery = gallery

    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)
        error = self.gallery.grid.cell_error(index.siblingAtColumn(0).data(), "rate")
        if error and self.gallery.errors.isChecked():
            option.text = (format_number(error.value, "0.00 %")
                           if isinstance(error.value, (int, float)) else str(error.value))

    def setEditorData(self, editor, index):
        name = index.siblingAtColumn(0).data()
        error = self.gallery.grid.cell_error(name, "rate")
        value = error.value if error and self.gallery.errors.isChecked() else self.gallery.grid.current_value(name, "rate")
        editor.setText(format_number(value * 100, "0.00") if isinstance(value, (float, int)) else str(value))
        editor.selectAll()

    def setModelData(self, editor, model, index):
        number = parse_number(editor.text())
        model.setData(index, number / 100 if number is not None else editor.text())

    def paint(self, painter, option, index):
        super().paint(painter, option, index)
        name = index.siblingAtColumn(0).data()
        if self.gallery.grid.cell_error(name, "rate") and self.gallery.errors.isChecked():
            color = QColor("#dc2626")
        elif self.gallery.grid.is_cell_modified(name, "rate") and self.gallery.marks.isChecked():
            color = QColor("#2563eb")
        else:
            return
        rect = option.rect.adjusted(0, 0, 0, -1)
        painter.fillRect(rect.left(), rect.top(), 3, rect.height(), color)
        color.setAlpha(32)
        painter.fillRect(rect, color)


def build_demo(self, tabs, preview, panel, label):
    tabs.addTab(QLabel("Edición por columna · Comisión\nRango ilustrativo · 0 a 100 %"), "Propiedades")
    example = QLabel(
        'Doble clic en Comisión para editar. Escribe 6 para indicar 6 %.\n\n'
        'from haeppycomplements.powergrid import ColumnDef, PowerGrid\n\n'
        'grid = PowerGrid([\n'
        '    ColumnDef("name", "Asesor", is_key=True),\n'
        '    ColumnDef("rate", "Comisión", type="number", editable=True,\n'
        '              format="0.00 %", minimum=0, maximum=1),\n'
        '], [["Ana", 0.05]], editable=True, track_changes=True)\n'
        'grid.changesChanged.connect(lambda *_: print(grid.get_changes()))\n'
        'grid.validationFailed.connect(print)\n\n'
        'En el modelo, 0,06 representa 6 %. La galería adapta la entrada a puntos porcentuales.'
    )
    example.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    tabs.addTab(example, "Ejemplo")
    layout = QVBoxLayout(preview)
    layout.setContentsMargins(0, 20, 0, 0)
    layout.setSpacing(16)
    outline = "background:white;border:1px solid #d5dfec;border-radius:9px;"
    card = panel(layout, padding=16, style=outline)
    heading = QHBoxLayout()
    card.addLayout(heading)
    label(heading, "Liquidación de comisiones", "font-size:20px;font-weight:600;")
    heading.addStretch()
    excel = QPushButton(svg_icon("excel.svg", "#168451"), " Excel")
    columns = QPushButton("Columnas")
    for button in (excel, columns):
        button.setStyleSheet("QPushButton{background:white;color:#243955;border:1px solid #cdd8e6;border-radius:5px;padding:6px 12px;} QPushButton:hover{background:#eff6ff;}")
        heading.addWidget(button)
    controls = panel(layout, True, 16, outline)
    label(controls, "Opciones de la galería", "font-weight:600;")
    controls.addStretch()
    self.marks = QCheckBox("Resaltar cambios")
    self.errors = QCheckBox("Mostrar errores")
    for toggle in (self.marks, self.errors):
        toggle.setChecked(True)
        toggle.setStyleSheet("color:#243955;spacing:7px;padding:4px 12px;")
        controls.addWidget(toggle)
    # Datos de demostración. Las marcas se pintan desde la galería.
    self.grid = PowerGrid([
        ColumnDef("name", "Asesor", width=242, is_key=True),
        ColumnDef("region", "Regional", width=190),
        ColumnDef("sales", "Ventas", type="number", width=220, format="$ #,##0"),
        ColumnDef("rate", "Comisión", type="number", stretch=True, format="0.00 %",
                  editable=True, minimum=0, maximum=1,
                  error_message="La comisión debe estar entre 0 % y 100 %."),
    ], rows=[list(row) for row in ROWS], editable=True, track_changes=True, zebra=False, row_height=39, tokens={"font_size": "11pt"})
    self.overlay = Marks(self)
    self.grid.table_view.setItemDelegateForColumn(3, self.overlay)
    card.addWidget(self.grid, 1)
    columns.clicked.connect(lambda: self.grid.show_columns_panel())
    excel.clicked.connect(lambda: self.grid.export_excel(save_dialog=True, open_file=False))
    self.warning = label(card, "",
                         "color:#b42332;background:#fff1f2;padding:10px;border-radius:5px;")
    self.status = label(card, "", "color:#52657e;font-size:14px;")

    def refresh():
        self.grid.table_view.viewport().update()
        errors = self.grid.get_errors()
        self.warning.setVisible(self.errors.isChecked() and bool(errors))
        self.warning.setText("\n".join(f"{e.row_key}  ·  {e.message}" for e in errors))
        parts = [f"{self.grid.visible_row_count()} de {self.grid.row_count()} registros"]
        count = len(self.grid.changed_rows())
        if self.marks.isChecked():
            parts.append("1 fila modificada" if count == 1 else f"{count} filas modificadas")
        if self.errors.isChecked():
            parts.append("1 error" if len(errors) == 1 else f"{len(errors)} errores")
        self.status.setText("     ·     ".join(parts))

    for toggle in (self.marks, self.errors):
        toggle.toggled.connect(refresh)
    self.grid.filtersChanged.connect(refresh)
    self.grid.changesChanged.connect(refresh)
    self.grid.errorsChanged.connect(refresh)
    model = self.grid.model
    model.setData(model.index(1, 3), .06)
    model.setData(model.index(3, 3), 1.10)
    refresh()
