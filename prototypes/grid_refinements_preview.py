"""Maqueta aislada · barra de resumen, filtros por valores y menús."""
import sys
from datetime import date
from PySide6.QtWidgets import QTreeWidget,QTreeWidgetItem
from pathlib import Path
from operator import add, sub, mul, truediv
HERE=Path(__file__).resolve()
sys.path.insert(0,str(HERE.parents[1]))
from gallery.main import Gallery, CAPTURE, label, panel
from gallery.components.haeppytreegrid_demo import button,combo,MUTED,money,percent
from haeppycomplements.powergrid import PowerGrid,ColumnDef
from haeppycomplements.haeppytreegrid import HaeppyTreeGrid,TreeNode
from haeppycomplements.powergrid.features.summaries import raw_summary, BAR_LABELS
from haeppycomplements.powergrid.ui.summary_bar import SummaryBar
from haeppycomplements.powergrid.ui.header import PowerHeader,TITLE_HEIGHT,OPTIONS_MARGIN,OPTIONS_SIZE
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QFrame,QLineEdit,QMenu,QLabel,
    QApplication,QListWidget,QListWidgetItem,QAbstractItemView,QComboBox,QPushButton,QStackedWidget)
from PySide6.QtCore import Qt,QPoint,QRect,QTimer,QSize,QEvent,QObject,QRectF
from PySide6.QtGui import QIcon,QPixmap,QPainter,QPen,QColor,QFont,QRegion
from PySide6.QtSvg import QSvgRenderer

BLUE="#2563eb"
NAVY="#142e50"
PATHS={
"up":"M7 20V4m-4 4 4-4 4 4M14 6h3m-3 5h5m-5 5h7",
"down":"M7 4v16m-4-4 4 4 4-4M14 6h7m-7 5h5m-5 5h3",
"clear":"M4 7h10M4 12h7M4 17h4m6-3 6 6m0-6-6 6",
"filter":"M3 4h18l-7 8v6l-4 2v-8Z",
"off":"M3 3l18 18M8 4h13l-5 6M4 5l6 7v8l4-2v-4",
"excel":"M5 3h10l4 4v14H5ZM14 3v5h5M9 11l5 6m0-6-5 6",
"copy":"M9 9h11v12H9zM15 6V3H4v12h2",
"cols":"M3 4h18v16H3zM9 4v16M15 4v16",
"pin":"M8 3h8m-7 0v6l-4 5h14l-4-5V3M12 14v7",
"unpin":"M3 3l18 18M10 3h6m-1 0v6l3 3M8 10l-3 4h9m-2 0v7",
"sum":"M19 6V4H5l8 8-8 8h14v-2",
"load":"M20 10a8 8 0 1 0-2 7m2-13v6h-6",
"ticks":"M4 4h16v16H4zM8 12l3 3 6-7",
"expand":"M7 9l5-5 5 5m-10 6 5 5 5-5",
"fold":"M7 4l5 5 5-5M7 20l5-5 5 5",
"fx":"M5 20c6 2 3-18 10-16M5 10h8m1 3 6 7m0-7-6 7",
"chev":"M6 9l6 6 6-6",
"find":"M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0m-2 5 6 6",
"check":"M5 12l5 5 9-10","dash":"M5 12h14"
}
def icon(name,color="#526985",size=18):
    pm=QPixmap(size*2,size*2)
    pm.fill(Qt.transparent)
    p=QPainter(pm)
    QSvgRenderer(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="{PATHS[name]}" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>'.encode()).render(p)
    p.end()
    pm.setDevicePixelRatio(2)
    return QIcon(pm)

def tick(state):
    pm=QPixmap(36,36)
    pm.fill(Qt.transparent)
    p=QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setBrush(QColor(BLUE if state else "white"))
    p.setPen(QPen(QColor(BLUE if state else "#a8bbd2"),2))
    p.drawRoundedRect(QRectF(2,2,32,32),7,7)
    if state:
        icon("check" if state==1 else "dash","white",16).paint(p,QRect(1,1,34,34))
    p.end()
    pm.setDevicePixelRatio(2)
    return QIcon(pm)

def clean(menu):
    actions=menu.actions()
    if actions and not actions[0].isEnabled() and actions[0].text().startswith(("Columna","Resumen")):
        menu.removeAction(actions[0])
        if len(actions)>1 and actions[1].isSeparator():
            menu.removeAction(actions[1])
    menu.setStyleSheet("""QMenu{background:white;border:1px solid #ccd9ea;border-radius:8px;padding:6px;color:#193453;font:13px 'Segoe UI'}
    QMenu::item{padding:7px 24px 7px 16px;border-radius:5px} QMenu::icon{padding-left:6px}
    QMenu::item:selected{background:#edf4ff;color:#1959c8} QMenu::item:disabled{color:#899bb2}
    QMenu::separator{height:1px;background:#e2eaf3;margin:5px 6px}""")
    for a in menu.actions():
        name=a.text().lower().replace("&","")
        for token,key in [("ascendente","up"),("descendente","down"),("quitar orden","clear"),
            ("quitar filtro","off"),("quitar todos","off"),("filtro","filter"),("filtrar","filter"),
            ("excel","excel"),("copiar","copy"),("columnas…","cols"),("descongelar","unpin"),
            ("congelar","pin"),("columnas","cols"),("resumen","sum"),("recargar","load"),
            ("casillas","ticks"),("expandir","expand"),("contraer","fold"),("calculado","fx")]:
            if token in name and not name.startswith(("columna ·","resumen ·")) and not a.isCheckable():
                a.setIcon(icon(key))
                break
    return menu

# Only patch the Qt classes in the isolated preview process.
original_layout=SummaryBar.relayout
def layout(self,h,v,frozen=()):
    original_layout(self,h,v,frozen)
    for i,c in self.cells.items():
        if not h.isSectionHidden(i):
            c.resize(h.sectionSize(i),self.height())
            c.setToolTip(c.text() or "Elegir resumen")
SummaryBar.relayout=layout

def area(h,rect,col):
    x=rect.right()-28
    if col==h._last_visible_logical():
        x-=OPTIONS_SIZE+OPTIONS_MARGIN
    return QRect(x,rect.top()+4,23,TITLE_HEIGHT-8)

original_paint=PowerHeader.paintSection
def paint(self,p,r,col):
    original_paint(self,p,r,col)
    if not hasattr(self,"preview") or not r.isValid():
        return
    active=self.preview.demo_proxy.get_value_filter(col) is not None
    box=area(self,r,col)
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    if box.left()<r.left()+p.fontMetrics().horizontalAdvance(self._columns[col].title)+42:
        p.fillRect(QRect(r.x(),r.y(),r.width(),TITLE_HEIGHT-1),QColor(self._tokens["header_bg"]))
        font=p.font()
        font.setBold(True)
        p.setFont(font)
        p.setPen(QColor(self._tokens["header_text"]))
        avail=max(0,box.left()-r.left()-10)
        arrow=" ↓" if self._sort_desc else " ↑"
        if self._sort_col!=col:
            arrow=""
        text=p.fontMetrics().elidedText(self._columns[col].title,Qt.ElideRight,max(0,avail-p.fontMetrics().horizontalAdvance(arrow)))
        p.drawText(QRect(r.left()+8,r.top(),avail,TITLE_HEIGHT),Qt.AlignVCenter|Qt.AlignLeft,text+arrow)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#d8e8ff" if active else self._tokens["header_bg"]))
    p.drawRoundedRect(QRectF(box),5,5)
    icon("filter" if active else "chev",BLUE if active else "#607590",16).paint(p,box.adjusted(3,3,-3,-3))
    p.restore()
PowerHeader.paintSection=paint

class Hit(QObject):
    def eventFilter(self,view,event):
        if event.type() not in (QEvent.MouseButtonPress,QEvent.MouseButtonRelease):
            return False
        if event.button()!=Qt.LeftButton:
            return False
        h=self.parent()
        pos=event.position().toPoint()
        i=h.logicalIndexAt(pos)
        if i<0:
            return False
        r=QRect(h.sectionViewportPosition(i),0,h.sectionSize(i),TITLE_HEIGHT)
        if not area(h,r,i).contains(pos):
            return False
        if event.type()==QEvent.MouseButtonPress:
            menu=h.preview.build_column_menu(i)
            h.preview.pop=menu
            menu.popup(view.mapToGlobal(QPoint(r.left(),TITLE_HEIGHT)))
        return True

from PySide6.QtWidgets import QToolButton,QSizeGrip

class Clear(QToolButton):
    def __init__(self,edit):
        super().__init__(edit)
        edit.setClearButtonEnabled(False)
        self.setFixedSize(20,20)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.NoFocus)
        self.setToolTip("Limpiar texto")
        self.setAccessibleName("Limpiar texto")
        self.clicked.connect(edit.clear)
        self.clicked.connect(edit.setFocus)
        edit.installEventFilter(self)
        edit.textChanged.connect(self.sync)
        self.sync(edit.text())
    def sync(self,text):
        self.parent().setTextMargins(0,0,22 if text else 0,0)
        self.setVisible(bool(text))
        self.raise_()
    def eventFilter(self,obj,event):
        if event.type()==QEvent.Resize:
            self.move(obj.width()-22,(obj.height()-20)//2)
        return False
    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#dceaff" if self.underMouse() else "#eef3fa"))
        p.drawEllipse(QRectF(1.5,1.5,17,17))
        p.setPen(QPen(QColor(BLUE if self.underMouse() else "#576f91"),1.5,Qt.SolidLine,Qt.RoundCap))
        p.drawLine(7,7,13,13)
        p.drawLine(7,13,13,7)
        p.end()

class Grip(QSizeGrip):
    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(BLUE if self.underMouse() else "#8299b6"),1.4,Qt.SolidLine,Qt.RoundCap))
        for i in (4,8,12):
            p.drawLine(15-i,15,15,15-i)
        p.end()

class Popup(QFrame):
    def __init__(self,g,title):
        super().__init__(g,Qt.Popup|Qt.FramelessWindowHint)
        self.setObjectName("Popup")
        self.setAccessibleName(title)
        self.setFixedWidth(256)
        self.setStyleSheet("""QFrame#Popup{background:white;border:1px solid #cddbeb;border-radius:9px}
        QLabel{font:13px 'Segoe UI';color:#536b87;background:transparent;border:none}
        QPushButton{font:13px 'Segoe UI';padding:4px 9px;background:white;border:1px solid #cfdaeb;border-radius:6px;color:#2353a8}
        QPushButton:hover{background:#eef5ff} QPushButton#primary{background:#2563eb;color:white;border:1px solid #2563eb}
        QPushButton#link{background:transparent;border:none;color:#2563eb;padding:4px 0}
        QLineEdit,QComboBox{padding:4px 7px;color:#173455;background:white;font:13px 'Segoe UI';border:1px solid #cbd8eb;border-radius:6px}
        QComboBox{padding-right:30px}
        QComboBox::drop-down{width:28px;border:none;background:transparent}
        QComboBox::down-arrow{image:none;width:0px;height:0px}
        QComboBox:hover,QLineEdit:focus{border-color:#90afe0}
        QComboBox QAbstractItemView{font:13px 'Segoe UI';background:white;color:#173455;border:1px solid #cbd8eb;selection-background-color:#edf4ff;selection-color:#1754ad;outline:none}
        QListWidget{border:0;background:white;color:#163456;font:13px 'Segoe UI';outline:none}
        QListWidget::item{height:27px;padding-left:2px;border-radius:5px}
        QListWidget::item:hover{background:#edf4ff}""")
        self.g=g
        self.box=QVBoxLayout(self)
        self.box.setContentsMargins(10,10,10,10)
        self.box.setSpacing(5)
    def btn(self,row,title,action,name=""):
        b=QPushButton(title)
        b.setObjectName(name)
        b.clicked.connect(lambda:action())
        row.addWidget(b)
        return b
    def line(self):
        row=QHBoxLayout()
        self.box.addLayout(row)
        return row
    def buttons(self,clear):
        r=self.line()
        self.footer=r
        self.btn(r,"Quitar",clear,"link")
        r.addStretch()
        self.btn(r,"Cancelar",self.close)
        self.btn(r,"Aplicar",self.apply,"primary")
    def show_at(self,pos,up=False):
        self.adjustSize()
        space=self.g.screen().availableGeometry()
        x=min(max(space.left(),pos.x()),space.right()-self.width())
        y=pos.y()-self.height()-4 if up else pos.y()
        self.move(x,min(max(y,space.top()),space.bottom()-self.height()))
        self.show()
class Values(Popup):
    def __init__(self,g,col):
        super().__init__(g,"Filtrar por valores · "+g._columns[col].title)
        self.col=col
        if g.tree_mode and g._pending:
            g._apply_pending()
        elif not g.tree_mode and g._pending_filter_cols:
            g._filter_timer.stop()
            g._apply_pending_filters()
        values=g._choices(col) if g.tree_mode else g._value_filter_values(col)
        self.all=list(values)
        model=g.model.values if g.tree_mode else g._model
        display=model.cache(col).display
        self.selected={display[i] for i in g.demo_proxy.visible_source_rows()
                       if not g.tree_mode or i in g._search_rows}
        self.dates=g._columns[col].type=="date"
        self.setMaximumWidth(16777215)
        self.setMinimumWidth(256)
        self.search=QLineEdit()
        self.search.clearButton=Clear(self.search)
        self.search.setPlaceholderText("Buscar valores…")
        self.search.addAction(icon("find"),QLineEdit.LeadingPosition)
        self.box.addWidget(self.search)
        r=self.line()
        self.master=self.btn(r,"Seleccionar todo",self.toggle,"link")
        r.addStretch()
        self.count=label(r,"","font:11px 'Segoe UI';color:#617590;")
        if self.dates:
            from haeppycomplements.powergrid.ui.filter_menu import ValueFilterMenu
            native=ValueFilterMenu(col,"",self.all,self,col_type="date",
                                   date_format=g._columns[col].effective_format)
            self.root=native._tree.invisibleRootItem()
            self.native=native
            self.items=QTreeWidget()
            self.items.setHeaderHidden(True)
            self.items.setIndentation(16)
            self.items.setExpandsOnDoubleClick(False)
            self.items.setStyleSheet("""QTreeWidget{border:0;background:white;color:#163456;font:13px 'Segoe UI';outline:none}
                QTreeWidget::item{height:27px;border-radius:4px}
                QTreeWidget::item:hover{background:#edf4ff}""")
        else:
            self.items=QListWidget()
        self.items.setIconSize(QSize(16,16))
        self.items.setSelectionMode(QAbstractItemView.NoSelection)
        self.items.setMinimumHeight(108)
        self.grip=Grip(self)
        self.grip.setFixedSize(18,18)
        self.grip.setToolTip("Arrastra para cambiar el tamaño")
        self.box.addWidget(self.items)
        self.items.itemClicked.connect(self.click)
        self.items.installEventFilter(self)
        self.search.textChanged.connect(self.fill)
        self.buttons(self.clear)
        self.footer.addSpacing(12)
        self.fill()
        self.grip.raise_()
    def sizeHint(self):
        return QSize(256,334 if self.dates else 280)
    def resizeEvent(self,event):
        super().resizeEvent(event)
        self.grip.move(self.width()-21,self.height()-21)
    def fill(self):
        q=self.search.text().strip().casefold()
        if self.dates:
            self.items.clear()
            self.visible=[]
            def branch(src,dst,match=False):
                for i in range(src.childCount()):
                    child=src.child(i)
                    value=child.text(0)
                    found=match or q in value.casefold()
                    item=QTreeWidgetItem([value])
                    if child.childCount():
                        branch(child,item,found)
                        vals=[v for j in range(item.childCount()) for v in item.child(j).data(0,Qt.UserRole)]
                    else:
                        vals=[value] if found else []
                        self.visible.extend(vals)
                    if vals:
                        item.setData(0,Qt.UserRole,vals)
                        dst.addChild(item)
            branch(self.root,self.items.invisibleRootItem())
            self.items.expandToDepth(2 if q else 0)
            if not self.visible:
                QTreeWidgetItem(self.items,["Sin coincidencias"]).setFlags(Qt.NoItemFlags)
            self.refresh()
            return
        self.visible=[x for x in self.all if q in x.casefold()]
        self.items.clear()
        for x in self.visible:
            QListWidgetItem(tick(int(x in self.selected)),x,self.items)
        if not self.visible:
            QListWidgetItem("Sin coincidencias",self.items).setFlags(Qt.NoItemFlags)
        self.refresh()
    def refresh(self):
        if self.dates:
            def paint(node):
                for i in range(node.childCount()):
                    child=node.child(i)
                    vals=child.data(0,Qt.UserRole) or []
                    if vals:
                        count=len(self.selected.intersection(vals))
                        child.setIcon(0,tick(0 if not count else 1 if count==len(vals) else 2))
                        paint(child)
            paint(self.items.invisibleRootItem())
        n=len(self.selected.intersection(self.visible))
        self.master.setIconSize(QSize(16,16))
        self.master.setIcon(tick(0 if not n else 1 if n==len(self.visible) else 2))
        self.master.setText("  Resultados" if self.search.text() else "  Seleccionar todo")
        self.count.setText(f"{len(self.selected)} de {len(self.all)}")
    def toggle(self):
        if self.selected.issuperset(self.visible):
            self.selected.difference_update(self.visible)
        else:
            self.selected.update(self.visible)
        self.refresh() if self.dates else self.fill()
    def click(self,item,*args):
        if self.dates:
            vals=item.data(0,Qt.UserRole) or []
            if self.selected.issuperset(vals):
                self.selected.difference_update(vals)
            else:
                self.selected.update(vals)
            self.refresh()
            return
        self.selected.symmetric_difference_update([item.text()])
        item.setIcon(tick(int(item.text() in self.selected)))
        self.refresh()
    def eventFilter(self,obj,event):
        if obj is self.items and event.type()==QEvent.KeyPress and event.key()==Qt.Key_Space:
            if self.items.currentItem() and self.visible:
                self.click(self.items.currentItem())
            return True
        return super().eventFilter(obj,event)
    def clear(self):
        self.selected=set(self.all)
        self.apply()
    def apply(self):
        if self.g.demo_proxy.get_text_filter(self.col) is not None:
            self.g.clear_column_filter(self.g._columns[self.col].key if self.g.tree_mode else self.col)
        self.g.pick(self.col,list(self.selected))
        self.close()
    def show_for_header(self,h,col):
        self.show_at(h.viewport().mapToGlobal(QPoint(h.sectionViewportPosition(col),TITLE_HEIGHT)))
        self.search.setFocus()

OPS={"÷":truediv,"×":mul,"+":add,"−":sub}
def fmt(x,pct):
    if x is None:
        return "—"
    return f"{x*(100 if pct else 1):,.2f}".translate(str.maketrans(".,",",."))+(" %" if pct else "")

class Selector(QComboBox):
    def paintEvent(self,event):
        super().paintEvent(event)
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor("#62748c"),1.2,Qt.SolidLine,Qt.RoundCap))
        p.translate(self.width()-17,self.height()//2)
        p.drawLine(-5,-2,0,3)
        p.drawLine(0,3,5,-2)
        p.end()

class Calculation(Popup):
    def __init__(self,g,key):
        super().__init__(g,"Resumen calculado · "+g.column_def(key).title)
        self.key=key
        self.fields=[]
        a,op,b,pct=g.calcs.get(key,("spent","÷","budget",True))
        names=[c for c in g._columns if c.type=="number" and c.key!=key]
        for title,initial in [("Primer resumen",a),("Operación",op),("Segundo resumen",b),("Mostrar como",pct)]:
            self.box.addWidget(QLabel(title))
            box=Selector()
            box.setAccessibleName(title)
            if title=="Operación":
                for k,v in zip(OPS,["Dividir","Multiplicar","Sumar","Restar"]):
                    box.addItem(k+"   "+v,k)
            elif title=="Mostrar como":
                box.addItem("Porcentaje",True)
                box.addItem("Número",False)
            else:
                for c in names:
                    box.addItem(c.title+" · "+BAR_LABELS.get(g.summary_op(c.key),"Sin resumen"),c.key)
            box.setCurrentIndex(max(0,box.findData(initial)))
            self.box.addWidget(box)
            self.fields.append(box)
        self.result=label(self.box,"","font-size:13px;font-weight:600;color:#1754ad;background:#eaf3ff;border-radius:6px;padding:6px;")
        self.buttons(self.clear)
        for b in self.fields:
            b.currentIndexChanged.connect(self.refresh)
        self.refresh()
    def args(self):
        return tuple(b.currentData() for b in self.fields)
    def refresh(self):
        self.result.setText("Resultado     "+self.g.calculate(self.args()))
    def clear(self):
        self.g.set_summary(self.key,None)
        self.close()
    def apply(self):
        self.g.set_summary(self.key,None)
        self.g.calcs[self.key]=self.args()
        self.g.redraw()
        self.close()

class Demo:
    def ready(self):
        self.demo_proxy=self.model.proxy if self.tree_mode else self._proxy
        self.calcs={"rate":("spent","÷","budget",True)}
        for h in [self._header]+([self.left] if self.tree_mode else []):
            for editor in h.editors().values():
                if editor.edit is not None and not hasattr(editor.edit,"customClear"):
                    editor.edit.customClear=Clear(editor.edit)
            h.preview=self
            h.hot=Hit(h)
            h.viewport().installEventFilter(h.hot)
        self.filtersChanged.connect(self.redraw)
        if self.tree_mode:
            self.summaryScopeChanged.connect(self.redraw)
        self.redraw()
    def pick(self,col,values):
        if self.tree_mode:
            self._value_filter(col,values)
        else:
            self._on_value_filter(col,values)
        self.redraw()
    def calculate(self,args):
        a,op,b,pct=args
        def read(key):
            what=self.summary_op(key)
            if not what or key in self.calcs:
                return None
            i=self._index[key] if self.tree_mode else self._col(key)
            model=self.model.values if self.tree_mode else self._model
            rows=self._scope_rows if self.tree_mode else self.demo_proxy.source_rows()
            return raw_summary(what,self._columns[i],model.cache(i),rows)
        try:
            return fmt(OPS[op](read(a),read(b)),pct)
        except (TypeError,ArithmeticError):
            return "—"
    def redraw(self,*args):
        if not hasattr(self,"calcs"):
            return
        self._header.viewport().update()
        if self.tree_mode:
            self.left.viewport().update()
        for i,c in enumerate(self._columns):
            cell=self._summary_bar.cells[i]
            if c.key in self.calcs:
                value=self.calculate(self.calcs[c.key])
                cell.setText(f'<span style="color:#205bc6">ƒx &nbsp; <b>{value}</b></span>')
            cell.setToolTip(cell.text() or "Elegir resumen")
        if hasattr(self,"report"):
            self.report()
    def _update_summaries(self,*args):
        super()._update_summaries(*args)
        self.redraw()
    def _summarize(self):
        super()._summarize()
        self.redraw()
    def set_summary(self,key,op):
        if hasattr(self,"calcs"):
            self.calcs.pop(key,None)
        super().set_summary(key,op)
        self.redraw()
    def formula(self,key):
        i=self._index[key] if self.tree_mode else self._col(key)
        cell=self._summary_bar.cells[i]
        self.pop=Calculation(self,key)
        self.pop.show_at(cell.mapToGlobal(QPoint(0,0)),True)
    def build_summary_menu(self,key):
        m=super().build_summary_menu(key)
        if self.column_def(key).type=="number":
            m.addSeparator()
            m.addAction("Resumen calculado…",lambda:self.formula(key))
        return clean(m)
    def build_value_filter_menu(self,col):
        return Values(self,col)
    def build_column_menu(self,col):
        return clean(super().build_column_menu(col))
    def build_options_menu(self):
        return clean(super().build_options_menu())
    def show_options_menu(self):
        self.pop=self.build_options_menu()
        b=self._header.options_button
        self.pop.popup(b.mapToGlobal(QPoint(b.width()-self.pop.sizeHint().width(),b.height()+4)))

class Flat(Demo,PowerGrid):
    tree_mode=False

class Tree(Demo,HaeppyTreeGrid):
    tree_mode=True
    def _pick_summary(self,col):
        cell=self._summary_bar.cells[col]
        self.pop=self.build_summary_menu(self._columns[col].key)
        self.pop.popup(cell.mapToGlobal(QPoint(0,-self.pop.sizeHint().height()-4)))

def grids():
    cols=[ColumnDef("region","Regional",width=158),ColumnDef("lead","Responsable",width=163),
          ColumnDef("budget","Presupuesto",type="number",width=155,format="#,##0",display_formatter=money),
          ColumnDef("spent","Ejecutado",type="number",width=150,format="#,##0",display_formatter=money),
          ColumnDef("rate","Cumplimiento",type="number",width=161,format="#,##0.00",display_formatter=percent),
          ColumnDef("date","Fecha",type="date",format="dd/MM/yyyy",width=136)]
    rows=[]
    for i,(region,lead,x,y) in enumerate([
        ("Norte","Ana López",320,256),("Sur","Luis Díaz",240,252),("Centro","María Pérez",180,126),
        ("Oriente","Juan Ruiz",210,170),("Occidente","Diana Gil",150,96),("Caribe","Laura Mejía",120,90),
        ("Pacífico","Carlos Ríos",100,84),("Andina","Sara Vélez",80,56),("Eje Cafetero","Diego León",60,54),
        ("Amazonía","Sofía Castro",40,36)]):
        day=date(2025+i//6,1+(i%6)//2,5+15*(i%2))
        rows.append(dict(date=day,region=region,lead=lead,budget=x*1000,spent=y*1000,rate=y*100/x))
    a=Flat(cols,rows,summary=True,zebra=False)
    groups=[TreeNode(str(k),name,[TreeNode(str(i+10),r["region"],data=r) for i,r in enumerate(rows) if i//5==k],expanded=True)
            for k,name in enumerate(["División A","División B"])]
    b=Tree(cols,nodes=groups,searchable=False)
    for key in ("budget","spent"):
        b.set_aggregation(key,"sum")
    for g in (a,b):
        g.ready()
        for key,op in [("region","count"),("budget","sum"),("spent","sum")]:
            g.set_summary(key,op)
    return a,b

class Preview(Gallery):
    def _choose_demo(self,*args):
        pass
    def _show_demo(self,n):
        self.resize(1320,860)
        self.caption.setText("Prototipo visual   ·   Ajustes")
        self.heading.setText("Resúmenes y filtros")
        for item in self.nav_items.values():
            item.mousePressEvent=lambda e:None
        page=QWidget()
        self.tabs.addTab(page,"Vista previa")
        layout=QVBoxLayout(page)
        layout.setContentsMargins(0,18,0,0)
        box=panel(layout,style="background:white;border:1px solid #d5dfec;border-radius:9px;")
        top=QHBoxLayout()
        box.addLayout(top)
        label(top,"Presupuesto por regional","font-size:20px;font-weight:600;color:#132e51;")
        top.addStretch()
        self.mode=combo(top,["PowerGrid","HaeppyTreeGrid"],164)
        button(top,"Vaciar resúmenes","Probar de izquierda a derecha",self.empty)
        button(top,"Restablecer","Volver a la vista inicial",self.reset)
        self.stack=QStackedWidget()
        box.addWidget(self.stack,1)
        self.tables=grids()
        for g in self.tables:
            self.stack.addWidget(g)
            g.report=self.report
        foot=panel(layout,style="background:white;border:1px solid #d5dfec;border-radius:9px;")
        row=QHBoxLayout()
        foot.addLayout(row)
        self.caption2=label(row,"","font-size:16px;color:#163560;font-weight:600;")
        row.addStretch()
        button(row,"Filtrar regionales","Abrir el filtro por valores",self.values)
        button(row,"Editar cálculo","Configurar el resumen de cumplimiento",lambda:self.current().formula("rate"))
        self.note=label(foot,"",MUTED)
        self.mode.currentIndexChanged.connect(self.switch)
        self.report()
        for title,text in [("Propiedades","Cada celda de resumen conserva el ancho de su columna. La flecha del título abre el menú. Un embudo azul indica un filtro por valores activo, incluso con la fila de filtros oculta."),
            ("Ejemplo","Vacía los resúmenes. Pulsa bajo Presupuesto y elige Suma. Repite en Ejecutado. En Cumplimiento selecciona Resumen calculado y divide Ejecutado entre Presupuesto. Filtra por Regional para comprobar el resultado.")]:
            tab=QWidget()
            self.tabs.addTab(tab,title)
            col=QVBoxLayout(tab)
            label(col,text).setWordWrap(True)
            col.addStretch()
    def switch(self,i):
        self.stack.setCurrentIndex(i)
        self.heading.setText("Resúmenes y filtros")
        a,b=self.nav_items["PowerGrid"],self.nav_items["HaeppyTreeGrid"]
        styles=a.styleSheet(),b.styleSheet()
        a.setStyleSheet(styles[1])
        b.setStyleSheet(styles[0])
        self.report()
    def current(self):
        return self.tables[self.mode.currentIndex()]
    def values(self):
        g=self.current()
        g.pop=g.build_value_filter_menu(0)
        g.pop.show_for_header(g._header,0)
    def empty(self):
        g=self.current()
        for c in g._columns:
            g.set_summary(c.key,None)
    def reset(self):
        g=self.current()
        g.clear_filters()
        self.empty()
        for key,op in [("region","count"),("budget","sum"),("spent","sum")]:
            g.set_summary(key,op)
        g.calcs["rate"]=("spent","÷","budget",True)
        g.redraw()
    def report(self):
        g=self.current()
        args=g.calcs.get("rate")
        if args:
            a,op,b,pct=args
            self.caption2.setText(f"{g.column_def(a).title}  {op}  {g.column_def(b).title}   =   {g.calculate(args)}")
        else:
            self.caption2.setText("Pulsa una celda de la barra para elegir su resumen")
        self.note.setText("La flecha abre el menú de la columna. El embudo azul indica un filtro por valores activo.")

if __name__=="__main__":
    from PySide6.QtWidgets import QStackedWidget
    app=QApplication([])
    app.setStyle("Fusion")
    app.styleHints().setColorScheme(Qt.ColorScheme.Light)
    font=QFont("Segoe UI")
    font.setPixelSize(15)
    app.setFont(font)
    w=Preview()
    w.setAttribute(Qt.WA_DontShowOnScreen,CAPTURE)
    w.show()
    if CAPTURE:
        from PySide6.QtTest import QTest
        QTest.qWait(350)
        g=w.current()
        g.pick(0,["Norte","Sur","Centro","Oriente","Occidente"])
        QTest.qWait(200)
        w.grab().save(str(HERE.with_suffix(".png")))
        for key,popup in [("filter",g.build_value_filter_menu(0)),("menu",g.build_column_menu(0)),("summary",g.build_summary_menu("rate")),("general",g.build_options_menu()),("calculation",Calculation(g,"rate"))]:
            popup.setAttribute(Qt.WA_DontShowOnScreen)
            popup.adjustSize()
            popup.show()
            QTest.qWait(100)
            popup.grab().save(str(HERE.with_name("grid_refinements_"+key+".png")))
            popup.close()
        g.clear_filters()
        g.set_filter("date","contains","05/")
        dates=g.build_value_filter_menu(5)
        dates.setAttribute(Qt.WA_DontShowOnScreen)
        dates.items.topLevelItem(0).child(0).setExpanded(True)
        dates.adjustSize()
        dates.show()
        QTest.qWait(120)
        dates.grab().save(str(HERE.with_name("grid_refinements_dates.png")))
        dates.resize(352,448)
        dates.items.expandAll()
        QTest.qWait(90)
        dates.grab().save(str(HERE.with_name("grid_refinements_resize.png")))
        dates.close()
        g.clear_filters()
        g.set_filter("region","contains","Sur")
        QTest.qWait(180)
        g._header.grab(QRect(0,0,320,g._header.height())).save(str(HERE.with_name("grid_refinements_clear.png")))
        w.close()
    else:
        sys.exit(app.exec())
