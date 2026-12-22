"""PG-04 · Maqueta aislada sobre el PowerGrid existente."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))
from gallery.main import Gallery, CAPTURE, panel, label
from PySide6.QtCore import Qt, QEvent, QRect, QTimer
from PySide6.QtGui import QColor, QFont, QIcon
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QHBoxLayout, QLabel, QPushButton,
    QStyleOptionViewItem, QVBoxLayout, QWidget,
)
from haeppycomplements.powergrid import ColumnDef, PowerGrid
from haeppycomplements.powergrid.core.delegates import GridDelegate
from haeppycomplements.powergrid.features.summaries import compute_summary

ROWS = [
    ["Ana López", "Norte", "Andina", 3450000, 172500],
    ["María Pérez", "Norte", "Andina", 5000000, 250000],
    ["Sofía Castro", "Norte", "Horizonte", 2900000, 145000],
    ["Juan Ruiz", "Sur", "Horizonte", 3400000, 170000],
    ["Diana Gil", "Sur", "Andina", 2400000, 120000],
    ["Luis Díaz", "Centro", "Andina", 1800000, 90000],
    ["Carlos Ríos", "Centro", "Horizonte", 2600000, 130000],
    ["Laura Mejía", "Centro", "Horizonte", 2750000, 137500],
    ["Pedro Silva", "Centro", "Andina", 2100000, 105000],
]
BAND, DETAIL = 38, 36
RIGHT = Qt.AlignVCenter | Qt.AlignRight
LEFT = Qt.AlignVCenter | Qt.AlignLeft


def draw_band(painter, rect, col, title, count, sums, depth=0, collapsed=False, icon=None):
    painter.save()
    painter.setClipRect(rect)
    painter.fillRect(rect, QColor("#edf4ff" if not depth else "#f2f5fa"))
    font = painter.font()
    font.setPixelSize(15)
    font.setWeight(QFont.Weight.DemiBold)
    painter.setFont(font)
    painter.setPen(QColor("#153768" if not depth else "#475974"))
    inner = rect.adjusted(10, 0, -10, 0)
    if col == 0:
        x = inner.left() + depth * 18
        slot = QRect(x, rect.top(), 18, rect.height())
        if icon is not None and not icon.isNull():
            icon.paint(painter, QRect(x, rect.center().y() - 8, 16, 16))
        else:
            painter.save()
            painter.setPen(QColor("#2563eb"))
            painter.translate(slot.center())
            if not collapsed:
                painter.rotate(90)
            painter.drawText(QRect(-9, -10, 18, 20), Qt.AlignCenter, ">")
            painter.restore()
        painter.setPen(QColor("#153768"))
        inner.setLeft(x + 25)
        painter.drawText(inner, LEFT, title)
    elif col == 1:
        painter.setPen(QColor("#506889"))
        painter.drawText(inner, LEFT, "1 asesor" if count == 1 else f"{count} asesores")
    elif col in sums:
        painter.drawText(inner, RIGHT, sums[col])
    painter.restore()


class GroupPaint(GridDelegate):
    def __init__(self, ui):
        super().__init__(ui.grid.tokens, ui.grid.table_view)
        self.ui = ui

    def paint(self, painter, option, index):
        opt = QStyleOptionViewItem(option)
        for path, rows, sums in self.ui.bands.get(index.row(), []):
            rect = QRect(opt.rect)
            rect.setHeight(BAND)
            draw_band(painter, rect, index.column(), path[-1], len(rows), sums,
                      len(path) - 1, path in self.ui.closed,
                      self.ui.collapsed_icon if path in self.ui.closed else self.ui.expanded_icon)
            opt.rect = opt.rect.adjusted(0, BAND, 0, 0)
        if opt.rect.height() > 0:
            if index.column() == 0 and self.ui.keys():
                opt.rect = opt.rect.adjusted(18 * len(self.ui.keys()), 0, 0, 0)
            super().paint(painter, opt, index)


class GroupsGallery(Gallery):
    def __init__(self, *, expanded_icon: QIcon = None, collapsed_icon: QIcon = None):
        self.expanded_icon = expanded_icon
        self.collapsed_icon = collapsed_icon
        super().__init__()

    def _choose_demo(self, event):
        self.tabs.setCurrentIndex(0)

    def _show_demo(self, number):
        self.caption.setText("Prototipo visual   ·   PG-04")
        page = QWidget()
        self.tabs.addTab(page, "Vista previa")
        self.tabs.addTab(QLabel("Agrupación por regional, empresa o ambas.\n"
                                "Subtotales de ventas y comisiones sobre registros filtrados."), "Propiedades")
        self.tabs.addTab(QLabel("Selecciona Regional → Empresa y contrae un grupo.\n"
                                "Filtra por Andina para recalcular los importes."), "Ejemplo")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 20, 0, 0)
        layout.setSpacing(16)
        outline = "background:white;border:1px solid #d5dfec;border-radius:9px;"
        card = panel(layout, padding=16, style=outline)
        heading = QHBoxLayout()
        card.addLayout(heading)
        label(heading, "Liquidación de comisiones", "font-size:20px;font-weight:600;")
        heading.addStretch()
        label(heading, "Agrupar por", "color:#52657e;font-size:14px;")
        self.group = QComboBox()
        self.group.addItems(["Regional", "Empresa", "Regional → Empresa", "Sin agrupación"])
        self.group.setStyleSheet("QComboBox{background:white;color:#153768;border:1px solid #c1d1e8;"
                                 "border-radius:6px;padding:6px 10px;min-width:160px;}")
        heading.addWidget(self.group)
        self.expand = QPushButton("Expandir todo")
        self.collapse = QPushButton("Contraer todo")
        for btn in (self.expand, self.collapse):
            btn.setStyleSheet("QPushButton{color:#1e56bb;background:white;border:1px solid #cbd8ea;"
                              "border-radius:6px;padding:7px 11px;} QPushButton:hover{background:#eff6ff;}"
                              "QPushButton:disabled{color:#8998ad;}")
            heading.addWidget(btn)
        self.grid = PowerGrid([
            ColumnDef("name", "Asesor", width=201, summary="count"),
            ColumnDef("region", "Regional", width=148),
            ColumnDef("company", "Empresa", width=164),
            ColumnDef("sales", "Ventas", type="number", width=185, format="$ #,##0", summary="sum"),
            ColumnDef("fee", "Comisión", type="number", stretch=True, format="$ #,##0", summary="sum"),
        ], rows=ROWS, summary=True, zebra=False, row_height=DETAIL, tokens={"font_size": "11pt"})
        card.addWidget(self.grid, 1)
        controls = panel(layout, True, 14, outline)
        self.status = label(controls, "", "color:#52657e;font-size:14px;")
        controls.addStretch()
        self.sub = QCheckBox("Subtotales")
        self.grand = QCheckBox("Barra de resumen")
        for toggle in (self.sub, self.grand):
            toggle.setChecked(True)
            toggle.setStyleSheet("color:#243955;spacing:7px;padding:3px 10px;")
            controls.addWidget(toggle)
        layout.setStretch(0, 1)
        self.closed = {("Centro",)}
        self.bands = {}
        self.view = self.grid.table_view
        self.paint_rows = GroupPaint(self)
        self.view.setItemDelegate(self.paint_rows)
        self.view.viewport().installEventFilter(self)
        self.grid.header.setSectionsMovable(False)
        self.grid.proxy.refreshed.connect(self.rebuild)
        self.group.currentIndexChanged.connect(lambda: self.set_closed(False))
        self.expand.clicked.connect(lambda: self.set_closed(False))
        self.collapse.clicked.connect(lambda: self.set_closed(True))
        self.sub.toggled.connect(self.rebuild)
        self.grand.toggled.connect(self.grid.set_summary_visible)
        self.grid.stateChanged.connect(lambda: self.grand.setChecked(self.grid.summary_visible()))
        self.rebuild()

    def keys(self):
        return [(1,), (2,), (1, 2), ()][self.group.currentIndex()]

    def sums(self, rows):
        return {col: compute_summary("sum", self.grid.model.get_column(col),
                                     self.grid.model.cache(col), rows, len(ROWS), False)
                for col in (3, 4)}

    def set_closed(self, collapse):
        self.closed = {(row[self.keys()[0]],) for row in ROWS} if collapse and self.keys() else set()
        self.rebuild()

    def rebuild(self):
        # Maqueta: pintar las bandas encima del primer detalle, sin insertar registros.
        self.bands.clear()
        keys = self.keys()
        proxy = self.grid.proxy
        rows = proxy.source_rows()
        vertical = self.view.verticalHeader()
        order, details = [], set()

        def visit(members, path):
            start = len(order)
            if path and path in self.closed:
                order.append(proxy.proxy_row(members[0]))
            elif len(path) == len(keys):
                for src in members:
                    row = proxy.proxy_row(src)
                    details.add(row)
                    order.append(row)
            else:
                column = keys[len(path)]
                groups = {}
                for src in members:
                    groups.setdefault(ROWS[src][column], []).append(src)
                for name in dict.fromkeys(r[column] for r in ROWS):
                    if name in groups:
                        visit(groups[name], path + (name,))
            if path:
                # La primera fila visual puede cambiar al ordenar los subgrupos.
                first = order[start]
                sums = self.sums(members) if self.sub.isChecked() else {}
                self.bands.setdefault(first, []).insert(0, (path, members, sums))

        visit(rows, ())
        for row in range(len(rows)):
            self.view.setRowHidden(row, row not in order)
        for pos, row in enumerate(order):
            vertical.moveSection(vertical.visualIndex(row), pos)
            self.view.setRowHeight(row, BAND * len(self.bands.get(row, [])) +
                                   (DETAIL if row in details else 0))
        self.status.setText(f"{len(rows)} de {len(ROWS)} registros    ·    {len(details)} detalles visibles")
        self.expand.setEnabled(bool(keys and rows))
        self.collapse.setEnabled(bool(keys and rows))
        self.sub.setEnabled(bool(keys))
        self.view.viewport().update()

    def eventFilter(self, obj, event):
        if (hasattr(self, "view") and obj is self.view.viewport()
                and event.type() == QEvent.MouseButtonPress and event.button() == Qt.LeftButton):
            y = int(event.position().y())
            row = self.view.rowAt(y)
            bands = self.bands.get(row, [])
            pos = (y - self.view.rowViewportPosition(row)) // BAND if row >= 0 else -1
            if 0 <= pos < len(bands):
                self.closed.symmetric_difference_update({bands[pos][0]})
                self.rebuild()
                return True
        return super().eventFilter(obj, event)


if __name__ == "__main__":
    app = QApplication([])
    app.setStyle("Fusion")
    if hasattr(app.styleHints(), "setColorScheme"):
        app.styleHints().setColorScheme(Qt.ColorScheme.Light)
    font = QFont("Segoe UI")
    font.setPixelSize(15)
    app.setFont(font)
    window = GroupsGallery()
    window.setAttribute(Qt.WA_DontShowOnScreen, CAPTURE)
    window.show()
    if CAPTURE:
        def capture():
            if not window.grab().save(str(HERE.with_suffix(".png"))):
                app.exit(1)
                return
            window.group.setCurrentIndex(2)
            window.closed = {("Norte",), ("Centro",)}
            window.rebuild()
            QTimer.singleShot(150, capture_south)

        def capture_south():
            app.exit(0 if window.grab().save(str(HERE.with_name("groups_sur.png"))) else 1)
        QTimer.singleShot(350, capture)
    sys.exit(app.exec())
