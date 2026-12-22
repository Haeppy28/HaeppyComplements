"""Maqueta aislada. Ejecutar con PySide6 o añadir --capture para obtener el PNG."""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1] / "src"))
CAPTURE = "--capture" in sys.argv
if CAPTURE:
    os.environ["QT_QPA_PLATFORM"] = "windows"
    os.environ["QT_SCALE_FACTOR"] = "1"

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import QStyledItemDelegate
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QFrame, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QTabWidget, QVBoxLayout, QWidget,
)
from haeppycomplements.powergrid import ColumnDef, PowerGrid
from haeppycomplements.powergrid.ui.icons import svg_icon

ROWS = [
    ("Ana López", "Norte", 3500000, .05),
    ("Juan Ruiz", "Sur", 2800000, .06),
    ("Luis Díaz", "Centro", 1200000, .04),
    ("María Pérez", "Norte", 4000000, 1.10),
    ("Diana Gil", "Sur", 1800000, .05),
    ("Carlos Ríos", "Centro", 2100000, .03),
]


def label(layout, text, style=""):
    item = QLabel(text)
    item.setStyleSheet("color:#152849; font-size:15px;" + style)
    layout.addWidget(item)
    return item


def panel(parent, horizontal=False, padding=16, style=""):
    box = QFrame()
    box.setObjectName("panel")
    box.setStyleSheet("QFrame#panel {" + style + "}")
    parent.addWidget(box)
    layout = (QHBoxLayout if horizontal else QVBoxLayout)(box)
    layout.setContentsMargins(*([padding] * 4))
    layout.setSpacing(12)
    return layout


class Marks(QStyledItemDelegate):
    def __init__(self, gallery):
        super().__init__(gallery.grid.table_view)
        self.gallery = gallery

    def paint(self, painter, option, index):
        self.gallery.grid.table_view.itemDelegate().paint(painter, option, index)
        name = index.siblingAtColumn(0).data()
        if name == "María Pérez" and self.gallery.errors.isChecked():
            color = QColor("#dc2626")
        elif name == "Juan Ruiz" and self.gallery.marks.isChecked():
            color = QColor("#2563eb")
        else:
            return
        rect = option.rect.adjusted(0, 0, 0, -1)
        painter.fillRect(rect.left(), rect.top(), 3, rect.height(), color)
        color.setAlpha(32)
        painter.fillRect(rect, color)


class Gallery(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("HaeppyComplements Gallery · Prototipo")
        self.resize(1232, 784)
        self.setStyleSheet("Gallery {background:white;}")
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        top = panel(root, True, 14, "background:white;border-bottom:1px solid #dbe3ef;")
        label(top, " H ", "background:#2563eb;color:white;font:bold 24px 'Segoe UI';border-radius:7px;")
        label(top, "HaeppyComplements Gallery", "font-size:21px;font-weight:700;")
        top.addStretch()
        label(top, "☼  Claro   ")
        body = QHBoxLayout()
        body.setSpacing(0)
        root.addLayout(body, 1)
        nav = panel(body, padding=18, style="background:#f3f7fc;border-right:1px solid #dbe3ef;")
        nav.parentWidget().setFixedWidth(250)
        search = QLineEdit(placeholderText="Buscar componente")
        search.setStyleSheet("background:white;border:1px solid #ced9e7;border-radius:6px;padding:9px;")
        nav.addWidget(search)
        for title, entries in [("DATOS", ["PowerGrid", "HaeppyTree", "HaeppyTreeGrid"]),
                               ("ENTRADA", ["HaeppySelect", "HaeppyCurrency", "HaeppyPeriod"])]:
            nav.addSpacing(10)
            label(nav, title, "font-size:12px;color:#62748c;font-weight:700;")
            for name in entries:
                selected = name == "PowerGrid"
                item = label(nav, name, "padding:9px 14px;border-radius:6px;" + (
                    "background:#2563eb;color:white;font-weight:600;" if selected else "color:#65748b;"))
                search.textChanged.connect(lambda s, w=item: w.setVisible(s.lower() in w.text().lower()))
        nav.addStretch()
        label(nav, "Prototipo visual   ·   PG-01", "color:#64748b;font-size:13px;")
        main = panel(body, padding=26, style="background:white;")
        label(main, "PowerGrid", "font-size:30px;font-weight:700;")
        tabs = QTabWidget()
        tabs.setStyleSheet("""
            QTabWidget::pane {border:0;border-top:1px solid #dde5ef;}
            QTabBar::tab {color:#52657e;padding:10px 18px;background:white;}
            QTabBar::tab:selected {color:#2563eb;border-bottom:3px solid #2563eb;font-weight:600;}
        """)
        main.addWidget(tabs, 1)
        preview = QWidget()
        tabs.addTab(preview, "Vista previa")
        tabs.addTab(QLabel("Edición por columna · Comisión\nRango ilustrativo · 0 a 100 %"), "Propiedades")
        tabs.addTab(QLabel("Ejemplo de uso disponible tras la aprobación de PG-01."), "Ejemplo")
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
            ColumnDef("rate", "Comisión", type="number", stretch=True, format="0.00 %"),
        ], rows=[list(row) for row in ROWS], zebra=False, row_height=39, tokens={"font_size": "11pt"})
        self.overlay = Marks(self)
        self.grid.table_view.setItemDelegateForColumn(3, self.overlay)
        card.addWidget(self.grid, 1)
        columns.clicked.connect(lambda: self.grid.show_columns_panel())
        excel.clicked.connect(lambda: self.grid.export_excel(save_dialog=True, open_file=False))
        self.warning = label(card, "María Pérez  ·  La comisión debe estar entre 0 % y 100 %.",
                             "color:#b42332;background:#fff1f2;padding:10px;border-radius:5px;")
        self.status = label(card, "", "color:#52657e;font-size:14px;")
        for toggle in (self.marks, self.errors):
            toggle.toggled.connect(self.refresh)
        self.grid.filtersChanged.connect(self.refresh)
        self.refresh()
        layout.setStretch(0, 1)

    def refresh(self):
        self.grid.table_view.viewport().update()
        self.warning.setVisible(self.errors.isChecked())
        parts = [f"{self.grid.visible_row_count()} de 6 registros"]
        if self.marks.isChecked():
            parts.append("1 fila modificada")
        if self.errors.isChecked():
            parts.append("1 error")
        self.status.setText("     ·     ".join(parts))


if __name__ == "__main__":
    app = QApplication([])
    app.setStyle("Fusion")
    app.styleHints().setColorScheme(Qt.ColorScheme.Light)
    font = QFont("Segoe UI")
    font.setPixelSize(15)
    app.setFont(font)
    window = Gallery()
    if CAPTURE:
        window.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    window.show()
    if CAPTURE:
        def capture():
            app.exit(0 if window.grab().save(str(HERE.with_suffix(".png"))) else 1)
        QTimer.singleShot(350, capture)
    sys.exit(app.exec())
