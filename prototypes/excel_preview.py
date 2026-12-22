"""PG-08. Vista previa local independiente de la biblioteca."""
import json
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from gallery.main import CAPTURE, Gallery, label, panel
from gallery.components.frozen_demo import rows, columns
from haeppycomplements.powergrid import (PowerGrid, ConditionalRule, ConditionalStyle,
                                         HeaderConfig, HeaderGroup, PagingConfig)
from haeppycomplements.powergrid import GroupConfig, GroupStyle
from haeppycomplements.powergrid.core.theme import load_style
from haeppycomplements.powergrid.features.excel_export import open_excel_file
from haeppycomplements.powergrid.core.group_engine import GroupEngine
from haeppycomplements.powergrid.ui.paging_bar import MUTED, combo
from PySide6.QtCore import Qt, QTimer, QProcess
from PySide6.QtGui import QFont, QActionGroup, QPainter
from PySide6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout,
                               QLabel, QMenu, QCheckBox, QFileDialog, QMessageBox)

NODE = Path(os.getenv("PG08_NODE", "C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1218-836-0_26.1218.836.0_x64__3k8sg7r9htsxt/dependencies/node"))
SAMPLE = ROOT / "outputs/01a29909-bbc6-7851-a3c0-5e82d05e7313/Comisiones.xlsx"
CUSTOM = dict(font_family="Arial", font_size="12pt", surface="#fbfffc", text="#123933",
              header_bg="#145849", header_text="#ffffff", border="#b8d9ce", muted="#21584c",
              summary_bg="#d5eee3", band_top_bg="#a3e0cc", band_top_alt="#bdebdc",
              band_top_text="#10483a", zebra="#eaf8f3", accent="#09775d",
              badge_danger_bg="#ffe1ce", badge_danger_text="#942e09")
BANDS = {"Equipo": ["id", "name"], "Gestión comercial": ["region", "sales"],
         "Liquidación": ["fee", "bonus", "adjustment", "net"]}


class PreviewGrid(PowerGrid):
    def build_options_menu(self):
        menu = super().build_options_menu()
        owner = self.window()
        export = menu.actions()[1]
        export.setEnabled(owner.job.state() == QProcess.NotRunning and all(owner.selection()))
        export.setToolTip("")
        options = QMenu("Opciones de Excel", menu)
        options.setObjectName(menu.objectName())
        options.setStyleSheet("QMenu#PowerGridOptionsMenu::indicator:checked {"
                             "background:#2463eb;border:3px solid #dceaff;border-radius:4px;}"
                             "QMenu#PowerGridOptionsMenu::indicator:exclusive {border-radius:8px;}")
        menu.insertMenu(menu.actions()[2], options)
        menu.excel = options
        scope = QActionGroup(options)
        for i, title in enumerate(("Página actual", "Todos los filtrados")):
            action = options.addAction(title)
            scope.addAction(action)
            action.setCheckable(True)
            action.setChecked(owner.scope == i)
            action.triggered.connect(lambda checked, index=i: setattr(owner, "scope", index))
        options.addSeparator()
        for i, title in enumerate(("Encabezados multinivel", "Formato condicional", "Total general")):
            action = options.addAction(title)
            action.setCheckable(True)
            action.setChecked(owner.options[i])
            action.toggled.connect(lambda checked, index=i: owner.options.__setitem__(index, checked))
        return menu

    def show_options_menu(self):
        menu = self.build_options_menu()
        self._options_popup = menu
        menu.popup(self._options_anchor(menu.sizeHint().width()))

    def set_summary_scope(self, scope):
        super().set_summary_scope(scope)
        self.window().refresh()

    def export_excel(self, path=None, save_dialog=False, open_file=True):
        self.window().export(None if save_dialog else path, open_file)


class ExcelGallery(Gallery):
    def _choose_demo(self, event):
        self.tabs.setCurrentIndex(0)

    def _show_demo(self, number):
        self.resize(1480, 870)
        old = next(x for x in self.findChildren(QLabel) if "☼" in x.text())
        top = old.parentWidget().layout()
        old.hide()
        label(top, "Tema de la tabla", MUTED)
        self.theme = combo(top, ["Claro", "Oscuro", "Personalizado"], 165)
        self.caption.setText("Prototipo visual   ·   PG-08")
        page = QWidget()
        self.tabs.addTab(page, "Vista previa")
        self.tabs.addTab(QLabel("Elige el alcance del resumen y las opciones de Excel en el menú de la tabla.\n"
                                "El total del archivo se calcula sobre los registros exportados.\n"
                                "Excel respeta la agrupación de la tabla y abre el libro al guardarlo."), "Propiedades")
        self.tabs.addTab(QLabel("Filtra Regional por Sur y exporta todos los filtrados.\n"
                                "Comprueba los cuatro asesores y el ajuste negativo de Juan Ruiz."), "Ejemplo")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 20, 0, 0)
        layout.setSpacing(14)
        outline = "background:white;border:1px solid #d5dfec;border-radius:9px;"
        card = panel(layout, style=outline)
        heading = QHBoxLayout()
        card.addLayout(heading)
        self.heading = label(heading, "Liquidación de comisiones", "font-size:20px;font-weight:600;")
        heading.addStretch()
        self.group = QCheckBox("Agrupar por regional")
        heading.addWidget(self.group)
        heading.addSpacing(20)
        self.status = label(heading, "", MUTED)
        indices = [0, 1, 2, 5, 7, 8, 9, 10]
        self.cols = [columns()[i] for i in indices]
        for c, w in zip(self.cols, [101, 158, 111, 171, 148, 148, 143, 155]):
            c.width = w
        data = [[row[i] for i in indices] for row in rows()]
        self.grid = g = PreviewGrid(self.cols, data, summary=True, row_height=36,
            zebra=True, frozen_count=2, tokens={"font_size": "11pt"},
            paging=PagingConfig(mode="paged", page_size=6, page_sizes=(6, 12)))
        g.set_header_config(HeaderConfig([HeaderGroup(str(i), title, keys)
                                         for i, (title, keys) in enumerate(BANDS.items())]))
        self.group.toggled.connect(self.apply_groups)
        self.card = card.parentWidget()
        card.addWidget(g, 1)
        layout.addWidget(g.paging_bar)
        layout.setStretch(0, 1)
        self.scope = 0
        self.options = [True, True, True]
        self.job = QProcess(self)
        self.job.finished.connect(self.done)
        g.pageLoaded.connect(self.refresh)
        g.filtersChanged.connect(self.refresh)
        g.stateChanged.connect(self.refresh)
        self.theme.currentIndexChanged.connect(self.apply_theme)
        self.apply_theme(0)
        self.refresh()

    def apply_groups(self, enabled):
        g = self.grid
        if not enabled:
            g.clear_grouping()
            return
        closed = [item.path for item in g.get_groups() if not item.expanded]
        t = g.tokens()
        style = GroupStyle(background=t["band_top_bg"], foreground=t["band_top_text"],
                           border_color=t["border"])
        g.set_grouping(GroupConfig(levels=["region"], style=style,
                                   subtotals={c.key: "sum" for c in self.cols[3:]}))
        for path in closed:
            g.collapse_group(path)

    def apply_theme(self, index):
        g = self.grid
        name = "dark" if index == 1 else "light"
        g.set_style(name)
        defaults = load_style(name)[1]
        palette = {key: defaults[key] for key in CUSTOM}
        palette["font_size"] = "11pt"
        g.set_tokens(CUSTOM if index == 2 else palette)
        t = g.tokens()
        self.card.setStyleSheet("QFrame#panel {background:%s;border:1px solid %s;border-radius:9px;}"
                                % (t["surface"], t["border"]))
        self.heading.setStyleSheet("font-size:20px;font-weight:600;color:" + t["text"])
        self.group.setStyleSheet("color:" + t["text"])
        self.status.setStyleSheet("font-size:14px;color:" + t["muted"])
        g.set_rules([ConditionalRule("negative", "adjustment", "lt", 0, ConditionalStyle(
            t["badge_danger_text"], t["badge_danger_bg"], bold=True))])
        if g.is_grouped():
            self.apply_groups(True)

    def selection(self):
        g = self.grid
        return (g.proxy.source_rows() if not self.scope else g._paging.all_rows,
                [k for k in g.visual_order() if g.column_visible(k)])

    def refresh(self, *_):
        if self.job.state() == QProcess.NotRunning:
            summary = "Total filtrado" if self.grid.get_paging().summary_scope == "filtered" else "Página actual"
            self.status.setText("Resumen · " + summary if self.grid.summary_visible() else "")

    def export(self, path=None, open_file=True):
        if self.job.state() != QProcess.NotRunning or not all(self.selection()):
            return
        if not path:
            path = QFileDialog.getSaveFileName(self, "Exportar a Excel", "Comisiones.xlsx",
                                               "Excel (*.xlsx)")[0]
        if not path:
            return
        g = self.grid
        indices, keys = self.selection()
        fields = g.column_keys()
        self.saved_path = str(Path(path).resolve())
        self.open_after_save = open_file
        sections = []
        if g.is_grouped():
            engine = g._groups
            if self.scope:
                engine = GroupEngine(g)
                engine.config = g.get_grouping()
                engine.overrides = g._groups.overrides.copy()
                engine.build()
                engine._branch((), indices)
            indices = []
            for key in engine.children[()]:
                members = engine.members[key]
                sections.append([engine.titles[key], len(members), engine.nodes[key].expanded])
                indices.extend(members)
        flags = self.options.copy()
        flags[0] &= g.header_groups_visible()
        flags[2] &= g.summary_visible()
        tokens = g.tokens()
        rule = g.get_rule("negative")
        group = g.get_grouping().style if sections else None
        bands = {}
        for i, band in enumerate(g.get_header_config().groups):
            style = band.style
            for key in band.columns:
                bands[key] = dict(title=band.title,
                    fill=(style and style.background) or tokens["band_top_alt" if i % 2 else "band_top_bg"],
                    text=(style and style.foreground) or tokens["band_top_text"])
        payload = dict(options=flags, sections=sections, zebra=g.zebra,
                       theme={k: tokens[k] for k in ("surface", "text", "header_bg", "header_text",
                              "summary_bg", "muted", "border", "zebra", "font_family", "font_size")},
                       group=dict(fill=group.background, text=group.foreground) if group else None,
                       negative=dict(enabled=rule.enabled, column=rule.column, value=rule.value,
                                     fill=rule.style.background, text=rule.style.foreground, bold=rule.style.bold),
                       cols=[dict(key=k, title=self.cols[fields.index(k)].title,
                                  width=g.column_width(k), band=bands[k])
                             for k in keys],
                       rows=[{k: g.model.get_raw_value(i, fields.index(k)) for k in keys}
                             for i in indices])
        work = ROOT / ".pytest_cache/pg08"
        work.mkdir(parents=True, exist_ok=True)
        builder = shutil.copyfile(HERE.with_suffix(".mjs"), work / "excel_preview.mjs")
        self.status.setText("Preparando archivo…")
        self.job.start(str(NODE / "bin/node.exe"), [str(builder), self.saved_path] + (["--review"] if "--sample" in sys.argv else []))
        self.job.write(json.dumps(payload).encode())
        self.job.closeWriteChannel()

    def done(self, code, *_):
        info = bytes(self.job.readAllStandardError() if code else self.job.readAllStandardOutput()).decode()
        if "--sample" in sys.argv:
            print(info[-900:])
            QApplication.exit(code)
            return
        self.refresh()
        if code:
            QMessageBox.warning(self, "Excel", info[-500:])
        else:
            if self.open_after_save:
                try:
                    open_excel_file(self.saved_path)
                except OSError as error:
                    QMessageBox.warning(self, "Excel", f"El archivo se guardó pero no se pudo abrir.\n{error}")


if __name__ == "__main__":
    app = QApplication([])
    app.setStyle("Fusion")
    if hasattr(app.styleHints(), "setColorScheme"):
        app.styleHints().setColorScheme(Qt.ColorScheme.Light)
    font = QFont("Segoe UI")
    font.setPixelSize(15)
    app.setFont(font)
    window = ExcelGallery()
    window.setAttribute(Qt.WA_DontShowOnScreen, CAPTURE or "--sample" in sys.argv)
    dark = "--dark" in sys.argv
    if dark:
        window.theme.setCurrentIndex(1)
        SAMPLE = SAMPLE.with_name("Comisiones-Oscuro.xlsx")
    window.show()
    if "--sample" in sys.argv:
        SAMPLE.parent.mkdir(parents=True, exist_ok=True)
        QTimer.singleShot(350, lambda: window.export(SAMPLE))
        QTimer.singleShot(45000, lambda: app.exit(2))
    elif CAPTURE:
        def capture():
            shot = window.grab()
            if dark:
                app.exit(0 if shot.save(str(HERE.with_name("excel_preview_dark.png"))) else 1)
                return
            grid = window.grid
            menu = grid.build_options_menu()
            sub = menu.excel
            for popup in (menu, sub):
                popup.ensurePolished()
                popup.adjustSize()
            menu.setActiveAction(sub.menuAction())
            pos = window.mapFromGlobal(grid._options_anchor(menu.width()))
            painter = QPainter(shot)
            painter.drawPixmap(pos, menu.grab())
            painter.drawPixmap(pos.x() - sub.width(), pos.y() + menu.actionGeometry(sub.menuAction()).top(), sub.grab())
            painter.end()
            app.exit(0 if shot.save(str(HERE.with_suffix(".png"))) else 1)
        QTimer.singleShot(350, capture)
    sys.exit(app.exec())
