"""Prueba aislada de paletas para PG-10 y HTG-07."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))
from gallery.main import CAPTURE
from gallery.components.grid_refinements_demo import grids
from haeppycomplements.powergrid.core import theme
from haeppycomplements.powergrid.ui import value_filter_menu as values
from haeppycomplements.powergrid.ui.header import PowerHeader
from haeppycomplements.powergrid.ui.icons import line_icon
from PySide6.QtCore import Qt, QRectF, QRect, QPoint
from PySide6.QtGui import QColor, QFont, QPainter, QPixmap, QIcon, QPen
from PySide6.QtWidgets import (QApplication, QWidget, QStackedWidget, QComboBox,
    QHBoxLayout, QVBoxLayout, QLabel, QPushButton, QColorDialog)

PALETTES = {"Verde":("#08765d","#def4ec"),"Violeta":("#773fc1","#f1e9ff"),
            "Terracota":("#ae452a","#fceae3"),"Azul":("#2563eb","#d8e8ff")}


def tick(state,t):
    pm=QPixmap(36,36)
    pm.fill(Qt.transparent)
    p=QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setBrush(QColor(t["accent" if state else "input_bg"]))
    p.setPen(QPen(QColor(t["accent" if state else "input_border"]),2))
    p.drawRoundedRect(QRectF(2,2,32,32),7,7)
    if state:
        line_icon("check" if state==1 else "dash",t["accent_text"],16).paint(p,QRect(1,1,34,34))
    p.end()
    pm.setDevicePixelRatio(2)
    return QIcon(pm)


paint = PowerHeader.paintSection
def paint_header(self,p,rect,col):
    paint(self,p,rect,col)
    grid=self._filter_grid()
    if not grid or not grid._has_value_filter(col):
        return
    box=self._menu_rect(rect,col)
    if box.left()<rect.left()+8:
        return
    t=self._tokens
    p.save()
    p.fillRect(box.adjusted(-1,-1,1,1),QColor(t["header_bg"]))
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(t["accent_soft"]))
    p.drawRoundedRect(QRectF(box),5,5)
    line_icon("filter",t["accent"],16).paint(p,box.adjusted(3,3,-3,-3))
    p.restore()


class Preview(QWidget):
    def __init__(self):
        super().__init__()
        self.resize(1060,620)
        self.setWindowTitle("HaeppyComplements · Paleta de la tabla")
        layout=QVBoxLayout(self)
        layout.setContentsMargins(22,18,22,20)
        layout.setSpacing(14)
        bar=QHBoxLayout()
        layout.addLayout(bar)
        bar.addWidget(QLabel("<b>Resúmenes y filtros</b>"))
        bar.addStretch()
        self.stack=QStackedWidget()
        self.tables=grids()
        self.mode=QComboBox()
        self.mode.addItems(["PowerGrid","HaeppyTreeGrid"])
        bar.addWidget(self.mode)
        self.palette_box=QComboBox()
        self.palette_box.addItems(PALETTES)
        bar.addWidget(self.palette_box)
        self.custom=QPushButton("Personalizar…")
        bar.addWidget(self.custom)
        layout.addWidget(self.stack)
        self.info=QLabel()
        layout.addWidget(self.info)
        for grid in self.tables:
            self.stack.addWidget(grid)
            grid.build_value_filter_menu(0).valueFilterChanged.emit(0,["Norte","Sur","Centro","Oriente","Occidente"])
        self.mode.currentIndexChanged.connect(self.stack.setCurrentIndex)
        self.palette_box.currentTextChanged.connect(lambda name:self.apply(*PALETTES[name]))
        self.custom.clicked.connect(self.choose)
        self.apply(*PALETTES["Verde"])

    def choose(self):
        color=QColorDialog.getColor(QColor(self.tables[0].tokens()["accent"]),self)
        if color.isValid():
            soft=QColor.fromRgbF(*(0.87+0.13*v for v in color.getRgbF()[:3]))
            self.apply(color.name(),soft.name())
            self.palette_box.setPlaceholderText(color.name())
            self.palette_box.blockSignals(True)
            self.palette_box.setCurrentIndex(-1)
            self.palette_box.blockSignals(False)

    def apply(self,accent,soft):
        ink="#ffffff" if QColor(accent).lightness()<155 else "#152849"
        t=dict(accent=accent,accent_text=ink,accent_soft=soft,summary_calculation=accent)
        self.setStyleSheet("Preview{background:white} QLabel{color:#223650} QComboBox,QPushButton{background:white;padding:6px 12px;border:1px solid #cfdbe6;border-radius:5px;color:"+accent+"}")
        for i,grid in enumerate(self.tables):
            if i:
                grid._tokens.update(t)
                rules,_=theme.load_style("light")
                grid.setStyleSheet(theme.render(rules,dict(grid.tokens(),check_mark=theme.check_mark_path(ink))))
                for h in (grid.left,grid._header):
                    h.set_tokens(grid.tokens())
                    h.viewport().update()
                grid._summarize()
            else:
                grid.set_tokens(t)
                grid._update_summaries()
        self.info.setText(f'Color principal <b style="color:{accent}">{accent}</b>     ·     Abre el embudo de Regional o el filtro por valores de Fecha.')


if __name__=="__main__":
    app=QApplication([])
    app.setStyle("Fusion")
    font=QFont("Segoe UI")
    font.setPixelSize(15)
    app.setFont(font)
    PowerHeader.paintSection=paint_header
    original=values.ValueFilterMenu.__init__
    def themed_menu(self,col,title,options,parent,*args,**kwargs):
        t=parent.tokens()
        values.tick=lambda state:tick(state,t)
        original(self,col,title,options,parent,*args,**kwargs)
        self.setStyleSheet(self.styleSheet().replace("#2353a8",t["accent"]).replace("#edf4ff",t["accent_soft"]))
    values.ValueFilterMenu.__init__=themed_menu
    w=Preview()
    w.setAttribute(Qt.WA_DontShowOnScreen,CAPTURE)
    w.show()
    if CAPTURE:
        from PySide6.QtTest import QTest
        QTest.qWait(260)
        g=w.tables[0]
        menu=g.build_value_filter_menu(0)
        menu.setParent(g,Qt.Widget)
        menu.resize(menu.sizeHint())
        menu.move(g._header.viewport().mapTo(g,QPoint(0,32)))
        menu.show()
        menu.raise_()
        QTest.qWait(160)
        w.grab().save(str(HERE.with_suffix(".png")))
        for grid in w.tables:
            for name,(accent,soft) in PALETTES.items():
                w.apply(accent,soft)
                w.stack.setCurrentWidget(grid)
                QTest.qWait(45)
                assert accent in grid._summary_bar.cells[4].text()
                for col in (0,5):
                    popup=grid.build_value_filter_menu(col)
                    pm=popup.master.icon().pixmap(16,16).toImage()
                    assert any(pm.pixelColor(x,y).name()==accent for x in range(pm.width()) for y in range(pm.height()))
                    popup.close()
                assert grid._header._tokens["accent"]==accent
                print(type(grid).__name__,name,"OK")
        w.close()
    else:
        sys.exit(app.exec())
