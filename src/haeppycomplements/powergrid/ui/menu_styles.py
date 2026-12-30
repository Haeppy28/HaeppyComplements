"""Shared compact menu and popover styles."""
from PySide6.QtWidgets import QFrame, QVBoxLayout, QHBoxLayout, QPushButton, QLabel
from PySide6.QtCore import Qt
from .icons import line_icon as icon


def themed(widget, style):
    tokens = getattr(widget.parent(), "_tokens", {})
    if not tokens or "surface" not in tokens:
        return style
    style = style.replace("#2563eb", tokens.get("accent", "#2563eb"))
    if tokens["surface"].lower() in ("#ffffff", "#fff", "white"):
        return style
    for key, colors in {
        "surface": ("white",), "text": ("#193453", "#163456", "#173455", "#536b87", "#2353a8", "#1959c8", "#1754ad"),
        "border": ("#ccd9ea", "#cddbeb", "#cfdaeb", "#cbd8eb"),
        "header_bg": ("#eef5ff", "#edf4ff", "#eaf3ff"),
    }.items():
        if key in tokens:
            for color in colors:
                style = style.replace(color, tokens[key])
    return style.replace("color:"+tokens["surface"]+";border:1px solid", "color:white;border:1px solid")


def label(layout, text, style):
    widget = QLabel(text)
    layout.addWidget(widget)
    widget.setStyleSheet(themed(layout.parentWidget(), style))
    return widget


def clean(menu):
    menu.setStyleSheet(themed(menu, """QMenu{background:white;border:1px solid #ccd9ea;border-radius:8px;padding:6px;color:#193453;font:13px 'Segoe UI'}
    QMenu::item{padding:7px 24px 7px 16px;border-radius:5px} QMenu::icon{padding-left:6px}
    QMenu::item:selected{background:#edf4ff;color:#1959c8} QMenu::item:disabled{color:#899bb2}
    QMenu::separator{height:1px;background:#e2eaf3;margin:5px 6px}"""))
    for a in menu.actions():
        name=a.text().lower().replace("&","")
        for token,key in [("ascendente","up"),("descendente","down"),("quitar orden","clear"),
            ("quitar filtro","off"),("quitar todos","off"),("filtro","filter"),("filtrar","filter"),
            ("excel","excel"),("copiar","copy"),("columnas…","cols"),("descongelar","unpin"),
            ("congelar","pin"),("columnas","cols"),("resumen","sum"),("recargar","load"),
            ("casillas","ticks"),("expandir","expand"),("contraer","fold"),("calculado","fx")]:
            if token in name and not name.startswith(("columna ·","resumen ·")) and not a.isCheckable():
                a.setIcon(icon(key, getattr(menu.parent(), "_tokens", {}).get("menu_icon", "#526985" if getattr(menu.parent(), "_tokens", {}).get("surface", "#ffffff")=="#ffffff" else "#b7c6db")))
                break
    return menu

class Popup(QFrame):
    def __init__(self,g,title):
        super().__init__(g,Qt.Popup|Qt.FramelessWindowHint)
        self.setObjectName("Popup")
        self.setAccessibleName(title)
        self.setFixedWidth(256)
        self.setStyleSheet(themed(self, """QFrame#Popup{background:white;border:1px solid #cddbeb;border-radius:9px}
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
        QListWidget::item:hover{background:#edf4ff}"""))
        from weakref import proxy
        self.g=proxy(g) if g is not None else None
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
        self.remove_button=self.btn(r,"Quitar",clear,"link")
        r.addStretch()
        self.btn(r,"Cancelar",self.close)
        self.apply_button=self.btn(r,"Aplicar",self.apply,"primary")
    def show_at(self,pos,up=False):
        self.adjustSize()
        if hasattr(self,"preferred_size"):
            self.resize(self.preferred_size().boundedTo(self.screen().availableGeometry().size()))
        space=self.screen().availableGeometry()
        x=min(max(space.left(),pos.x()),space.right()-self.width())
        y=pos.y()-self.height()-4 if up else pos.y()
        self.move(x,min(max(y,space.top()),space.bottom()-self.height()))
        self.show()
