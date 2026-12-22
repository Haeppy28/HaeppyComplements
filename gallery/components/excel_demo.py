"""PG-08 · Exportación avanzada con los estilos activos."""
from PySide6.QtWidgets import QVBoxLayout, QHBoxLayout, QLabel, QCheckBox
from haeppycomplements.powergrid import (PowerGrid, ConditionalRule, ConditionalStyle,
    HeaderConfig, HeaderGroup, PagingConfig, GroupConfig, GroupStyle)
from haeppycomplements.powergrid.core.theme import load_style
from haeppycomplements.powergrid.ui.paging_bar import MUTED, combo
from .frozen_demo import rows, columns

CUSTOM = dict(font_family="Arial", font_size="12pt", surface="#fbfffc", text="#123933",
              header_bg="#145849", header_text="#ffffff", border="#b8d9ce", muted="#21584c",
              summary_bg="#d5eee3", band_top_bg="#a3e0cc", band_top_alt="#bdebdc",
              band_top_text="#10483a", zebra="#eaf8f3", accent="#09775d",
              badge_danger_bg="#ffe1ce", badge_danger_text="#942e09")
BANDS = {"Equipo": ["id", "name"], "Gestión comercial": ["region", "sales"],
         "Liquidación": ["fee", "bonus", "adjustment", "net"]}


def build_excel(window, tabs, page, panel, label):
    window.excel_demo = ExcelDemo(window, tabs, page, panel, label)


class ExcelDemo:
    def __init__(self, window, tabs, page, panel, label):
        self.tabs = tabs
        window.resize(1480, 870)
        old = window.theme_caption
        top = old.parentWidget().layout()
        self.old = old
        old.hide()
        self.theme_label = label(top, "Tema de la tabla", MUTED)
        self.theme = combo(top, ["Claro", "Oscuro", "Personalizado"], 165)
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
        self.grid = g = PowerGrid(self.cols, data, summary=True, row_height=36,
            zebra=True, frozen_count=2, tokens={"font_size": "11pt"},
            paging=PagingConfig(mode="paged", page_size=6, page_sizes=(6, 12)))
        g.set_header_config(HeaderConfig([HeaderGroup(str(i), title, keys)
                                         for i, (title, keys) in enumerate(BANDS.items())]))
        window.grid = g
        self.group.toggled.connect(self.apply_groups)
        self.card = card.parentWidget()
        card.addWidget(g, 1)
        layout.addWidget(g.paging_bar)
        layout.setStretch(0, 1)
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

    def refresh(self, *_):
        summary = "Total filtrado" if self.grid.get_paging().summary_scope == "filtered" else "Página actual"
        self.status.setText("Resumen · " + summary if self.grid.summary_visible() else "")

    def dismiss(self):
        for widget in (self.theme, self.theme_label):
            widget.hide()
            widget.deleteLater()
        self.old.show()
