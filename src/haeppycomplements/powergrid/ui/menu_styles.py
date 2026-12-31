"""Shared compact menu and popover styles."""
from PySide6.QtWidgets import QFrame, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QMenu
from PySide6.QtCore import Qt
from .icons import line_icon as icon

from ..core import theme
from ..core.control_palette import resolve, widget_tokens


def colors(widget):
    return widget_tokens(widget) or resolve(theme.load_style("light")[1], {})


def themed(widget, style):
    return theme.render(style, colors(widget))


def style_excel(options, tokens):
    options._excel_palette = True
    options.setStyleSheet(theme.render("""
        QMenu#PowerGridOptionsMenu::indicator:checked {
            background:@accent;border:3px solid @accent_soft;border-radius:4px;}
        QMenu#PowerGridOptionsMenu::indicator:exclusive {border-radius:8px;}
        """, tokens))


def refresh_controls(grid):
    # Direct children only. Nested grids may have their own palette.
    for control in grid.children():
        if isinstance(control, Popup):
            control.apply_palette()
        elif isinstance(control, QMenu) and getattr(control, "_compact_menu", False):
            clean(control)


def label(layout, text, style):
    widget = QLabel(text)
    layout.addWidget(widget)
    widget._template = style
    widget.setStyleSheet(themed(layout.parentWidget(), style))
    return widget


def clean(menu):
    menu._compact_menu = True
    tokens = colors(menu)
    rules = """QMenu{background:@surface;border:1px solid @border;border-radius:8px;padding:6px;color:@text;font:13px 'Segoe UI'}
    QMenu::item{padding:7px 24px 7px 16px;border-radius:5px} QMenu::icon{padding-left:6px}
    QMenu::item:selected{background:@hover;color:@accent} QMenu::item:disabled{color:@muted}
    QMenu::separator{height:1px;background:@border;margin:5px 6px}"""
    if getattr(menu, "calculated", False):
        rules += "QMenu::indicator:checked{image:none;background:@input_bg;border:1px solid @input_border;}"
    menu.setStyleSheet(theme.render(rules, tokens))
    for a in menu.actions():
        if a.menu() and getattr(a.menu(), "_excel_palette", False):
            style_excel(a.menu(), tokens)
        name=a.text().lower().replace("&","")
        for token,key in [("ascendente","up"),("descendente","down"),("quitar orden","clear"),
            ("quitar filtro","off"),("quitar todos","off"),("filtro","filter"),("filtrar","filter"),
            ("excel","excel"),("copiar","copy"),("columnas…","cols"),("descongelar","unpin"),
            ("congelar","pin"),("columnas","cols"),("resumen","sum"),("recargar","load"),
            ("casillas","ticks"),("expandir","expand"),("contraer","fold"),("calculado","fx")]:
            if token in name and not name.startswith(("columna ·","resumen ·")) and not a.isCheckable():
                a.setIcon(icon(key, tokens["menu_icon"]))
                break
    return menu

class Popup(QFrame):
    def __init__(self,g,title):
        super().__init__(g,Qt.Popup|Qt.FramelessWindowHint)
        self.setObjectName("Popup")
        self.setAccessibleName(title)
        self.setFixedWidth(256)
        self._template = """QFrame#Popup{background:@surface;border:1px solid @popup_border;border-radius:9px}
        QLabel{font:13px 'Segoe UI';color:@muted;background:transparent;border:none}
        QPushButton{font:13px 'Segoe UI';padding:4px 9px;background:@surface;border:1px solid @popup_button_border;border-radius:6px;color:@accent}
        QPushButton:hover{background:@hover} QPushButton#primary{background:@accent;color:@accent_text;border:1px solid @accent}
        QPushButton#link{background:transparent;border:none;color:@accent;padding:4px 0}
        QLineEdit,QComboBox{padding:4px 7px;color:@popup_input_text;background:@input_bg;font:13px 'Segoe UI';border:1px solid @popup_input_border;border-radius:6px}
        QComboBox{padding-right:30px}
        QComboBox::drop-down{width:28px;border:none;background:transparent}
        QComboBox::down-arrow{image:none;width:0px;height:0px}
        QComboBox:hover,QLineEdit:focus{border-color:@accent}
        QComboBox QAbstractItemView{font:13px 'Segoe UI';background:@surface;color:@text;border:1px solid @input_border;selection-background-color:@selection_bg;selection-color:@selection_text;outline:none}
        QListWidget{border:0;background:@surface;color:@popup_text;font:13px 'Segoe UI';outline:none}
        QListWidget::item{height:27px;padding-left:2px;border-radius:5px}
        QListWidget::item:hover{background:@hover}"""
        self.setStyleSheet(themed(self,self._template))
        from weakref import proxy
        self.g=proxy(g) if g is not None else None
        self.box=QVBoxLayout(self)
        self.box.setContentsMargins(10,10,10,10)
        self.box.setSpacing(5)
    def apply_palette(self):
        self.setStyleSheet(themed(self, self._template))
        for widget in self.findChildren(QLabel):
            if hasattr(widget, "_template"):
                widget.setStyleSheet(themed(self, widget._template))
        self.update()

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
