"""Galería de componentes. --capture guarda la vista para comparación."""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1] / "src"))
CAPTURE = "--capture" in sys.argv
if CAPTURE:
    if sys.platform == "win32":
        os.environ["QT_QPA_PLATFORM"] = "windows"
    os.environ["QT_SCALE_FACTOR"] = "1"

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication, QFrame, QHBoxLayout, QLabel, QLineEdit,
    QTabWidget, QVBoxLayout, QWidget, QMenu,
)
if __package__:
    from .components.format_demo import build_format
    from .components.excel_demo import build_excel
    from .components.paging_demo import build_paging
    from .components.headers_demo import build_headers
    from .components.frozen_demo import build_frozen
    from .components.groups_demo import build_groups
    from .components.views_demo import build_views
    from .components.conditional_demo import build_demo as build_conditional
    from .components.powergrid_demo import build_demo
else:
    from components.format_demo import build_format
    from components.excel_demo import build_excel
    from components.paging_demo import build_paging
    from components.headers_demo import build_headers
    from components.frozen_demo import build_frozen
    from components.groups_demo import build_groups
    from components.views_demo import build_views
    from components.conditional_demo import build_demo as build_conditional
    from components.powergrid_demo import build_demo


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


class Gallery(QWidget):
    def __init__(self, conditional=False, views=False, groups=False, frozen=False, headers=False, paging=False, excel=False, formatting=False):
        super().__init__()
        self.setWindowTitle("HaeppyComplements Gallery")
        self.resize(1232, 784)
        self.setStyleSheet("Gallery {background:white;}")
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        top = panel(root, True, 14, "background:white;border-bottom:1px solid #dbe3ef;")
        label(top, " H ", "background:#2563eb;color:white;font:bold 24px 'Segoe UI';border-radius:7px;")
        label(top, "HaeppyComplements Gallery", "font-size:21px;font-weight:700;")
        top.addStretch()
        self.theme_caption = label(top, "☼  Claro   ")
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
                if selected:
                    item.setCursor(Qt.CursorShape.PointingHandCursor)
                    item.setToolTip("Elegir demostración de PowerGrid")
                    item.mousePressEvent = self._choose_demo
                search.textChanged.connect(lambda s, w=item: w.setVisible(s.lower() in w.text().lower()))
        nav.addStretch()
        self.caption = label(nav, "", "color:#64748b;font-size:13px;")
        main = panel(body, padding=26, style="background:white;")
        label(main, "PowerGrid", "font-size:30px;font-weight:700;")
        tabs = QTabWidget()
        tabs.setStyleSheet("""
            QTabWidget::pane {border:0;border-top:1px solid #dde5ef;}
            QTabBar::tab {color:#52657e;padding:10px 18px;background:white;}
            QTabBar::tab:selected {color:#2563eb;border-bottom:3px solid #2563eb;font-weight:600;}
        """)
        main.addWidget(tabs, 1)
        self.tabs = tabs
        self._show_demo(9 if formatting else 8 if excel else 7 if paging else 6 if headers else 5 if frozen else 4 if groups else 3 if views else 2 if conditional else 1)

    def _choose_demo(self, event):
        menu = QMenu(self)
        editing = menu.addAction("PG-01 · Edición y validación")
        conditional = menu.addAction("PG-02 · Formato condicional")
        views = menu.addAction("PG-03 · Vistas de usuario")
        groups = menu.addAction("PG-04 · Agrupaciones y subtotales")
        frozen = menu.addAction("PG-05 · Columnas congeladas")
        headers = menu.addAction("PG-06 · Encabezados multinivel")
        paging = menu.addAction("PG-07 · Paginación y carga diferida")
        excel = menu.addAction("PG-08 · Exportación avanzada a Excel")
        formatting = menu.addAction("PG-09 · Formato y ordenamiento")
        action = menu.exec(event.globalPosition().toPoint())
        if action == formatting:
            self._show_demo(9)
        elif action == excel:
            self._show_demo(8)
        elif action == paging:
            self._show_demo(7)
        elif action == headers:
            self._show_demo(6)
        elif action == frozen:
            self._show_demo(5)
        elif action == groups:
            self._show_demo(4)
        elif action == views:
            self._show_demo(3)
        elif action in (editing, conditional):
            self._show_demo(2 if action == conditional else 1)
        menu.deleteLater()

    def _show_demo(self, number):
        if getattr(self, "excel_demo", None):
            self.excel_demo.dismiss()
            self.excel_demo = None
        self.format_demo = None
        while self.tabs.count():
            page = self.tabs.widget(0)
            self.tabs.removeTab(0)
            page.deleteLater()
        self.caption.setText(f"Prototipo visual   ·   PG-{number:02d}")
        preview = QWidget()
        self.tabs.addTab(preview, "Vista previa")
        builder = {1: build_demo, 2: build_conditional, 3: build_views, 4: build_groups, 5: build_frozen,
                   6: build_headers, 7: build_paging, 8: build_excel, 9: build_format}[number]
        builder(self, self.tabs, preview, panel, label)


if __name__ == "__main__":
    app = QApplication([])
    app.setStyle("Fusion")
    if hasattr(app.styleHints(), "setColorScheme"):
        app.styleHints().setColorScheme(Qt.ColorScheme.Light)
    font = QFont("Segoe UI")
    font.setPixelSize(15)
    app.setFont(font)
    window = Gallery(conditional="--pg02" in sys.argv, views="--pg03" in sys.argv, groups="--pg04" in sys.argv,
                     frozen="--pg05" in sys.argv, headers="--pg06" in sys.argv, paging="--pg07" in sys.argv,
                     excel="--pg08" in sys.argv, formatting="--pg09" in sys.argv)
    if CAPTURE:
        window.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    window.show()
    if CAPTURE:
        def capture():
            app.exit(0 if window.grab().save(str(HERE.with_suffix(".png"))) else 1)
        QTimer.singleShot(350, capture)
    sys.exit(app.exec())
