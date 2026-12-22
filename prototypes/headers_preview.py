"""PG-06. Encabezados multinivel sobre la demostración real de PG-05."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))
from gallery.main import CAPTURE, Gallery, label, panel
from gallery.components.frozen_demo import build_frozen
from PySide6.QtCore import QEvent, QRect, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import QApplication, QComboBox, QVBoxLayout, QWidget


PATHS = {
    key: (section, group)
    for section, group, keys in [
        ("Equipo", "Identificación", ("id", "name")),
        ("Gestión comercial", "Asignación", ("region", "company")),
        ("Gestión comercial", "Resultados", ("goal", "sales", "ratio")),
        ("Liquidación", "Ingresos", ("fee", "bonus")),
        ("Liquidación", "Pago", ("adjustment", "net")),
    ]
    for key in keys
}


class HeaderBands(QWidget):
    HEIGHT = 29

    def __init__(self, grid):
        super().__init__(grid.parentWidget())
        self.grid = grid
        self.keys = grid.column_keys()
        self.set_levels(3)
        header = grid.header
        for signal in (header.sectionMoved, header.sectionResized, header.geometriesChanged,
                       grid.frozenColumnsChanged, grid.stateChanged,
                       grid.table_view.horizontalScrollBar().valueChanged):
            signal.connect(self.refresh)
        grid.table_view.viewport().installEventFilter(self)

    def refresh(self, *_):
        self.update()

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Resize:
            self.update()
        return False

    def set_levels(self, levels):
        self.levels = levels
        self.setFixedHeight((levels - 1) * self.HEIGHT)
        self.setVisible(levels > 1)
        self.update()

    def spans(self, depth):
        header = self.grid.header
        fixed = set(self.grid.frozen_columns())
        edge = sum(self.grid.column_width(k) for k in fixed)
        origin = header.viewport().mapTo(self.grid, header.viewport().rect().topLeft()).x()
        end = origin + header.viewport().width()
        runs = []
        for visual in range(header.count()):
            col = header.logicalIndex(visual)
            if header.isSectionHidden(col):
                continue
            key = self.keys[col]
            path = PATHS[key][:depth + 1]
            pinned = key in fixed
            x = header.sectionPosition(col) if pinned else origin + header.sectionViewportPosition(col)
            right = min(x + header.sectionSize(col), edge if pinned else end)
            left = max(x, 0 if pinned else origin + edge)
            if right <= left:
                continue
            if runs and runs[-1][:2] == (path, pinned):
                left = runs.pop()[2]
            runs.append((path, pinned, left, right))
        return runs

    def paintEvent(self, event):
        painter = QPainter(self)
        font = self.font()
        font.setWeight(QFont.DemiBold)
        font.setPixelSize(14)
        painter.setFont(font)
        for row, depth in enumerate(range(3 - self.levels, 2)):
            palette = ("#dceaff", "#cfe2ff") if depth == 0 else ("#eef5ff", "#e6f0ff")
            painter.setPen(QColor("#17468b" if depth == 0 else "#345579"))
            for path, pinned, left, right in self.spans(depth):
                labels = list(dict.fromkeys(p[:depth + 1] for p in PATHS.values()))
                rect = QRect(left, row * self.HEIGHT, right - left, self.HEIGHT)
                painter.fillRect(rect, QColor(palette[labels.index(path) % 2]))
                if rect.width() > 32:
                    text = painter.fontMetrics().elidedText(path[-1], Qt.ElideRight, rect.width() - 12)
                    painter.drawText(rect, Qt.AlignCenter, text)
        if self.grid.frozen_count():
            edge = sum(self.grid.column_width(k) for k in self.grid.frozen_columns())
            painter.fillRect(edge, 0, 2, self.height(), QColor(self.grid.tokens()["frozen_divider"]))
        painter.end()


class HeadersGallery(Gallery):
    def _choose_demo(self, event):
        self.tabs.setCurrentIndex(0)

    def _show_demo(self, number):
        self.caption.setText("Prototipo visual   ·   PG-06")
        page = QWidget()
        self.tabs.addTab(page, "Vista previa")
        build_frozen(self, self.tabs, page, panel, label)
        for view in (self.grid.table_view, self.grid._frozen_view):
            view.verticalHeader().setDefaultSectionSize(38)
        self.tabs.widget(1).setText("Elige de uno a tres niveles. Los filtros permanecen bajo los títulos de columna.")
        self.tabs.widget(2).setText("Pulsa Final para ver Liquidación. Mueve Bono después de Ajuste y observa los grupos.")
        card = self.grid.parentWidget().layout()
        heading = card.itemAt(0).layout()
        levels_label = label(heading, "Niveles", "font-size:14px;color:#52657e;")
        heading.insertWidget(2, heading.takeAt(heading.count() - 1).widget())
        self.levels = QComboBox()
        self.levels.addItems(["1", "2", "3"])
        self.levels.setCurrentIndex(2)
        self.levels.setStyleSheet(self.choice.styleSheet().replace("155px", "42px"))
        heading.insertWidget(3, self.levels)
        heading.insertSpacing(4, 12)
        levels_label.setBuddy(self.levels)
        stack = QVBoxLayout()
        stack.setSpacing(0)
        card.removeWidget(self.grid)
        card.addLayout(stack, 1)
        self.bands = HeaderBands(self.grid)
        stack.addWidget(self.bands)
        stack.addWidget(self.grid, 1)
        self.levels.currentIndexChanged.connect(lambda i: self.bands.set_levels(i + 1))


if __name__ == "__main__":
    app = QApplication([])
    app.setStyle("Fusion")
    if hasattr(app.styleHints(), "setColorScheme"):
        app.styleHints().setColorScheme(Qt.ColorScheme.Light)
    font = QFont("Segoe UI")
    font.setPixelSize(15)
    app.setFont(font)
    window = HeadersGallery()
    window.setAttribute(Qt.WA_DontShowOnScreen, CAPTURE)
    window.show()
    if CAPTURE:
        def capture():
            app.exit(0 if window.grab().save(str(HERE.with_suffix(".png"))) else 1)
        QTimer.singleShot(350, capture)
    sys.exit(app.exec())
