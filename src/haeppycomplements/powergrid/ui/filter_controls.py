"""Controls for filters in the header and value popup."""
from functools import lru_cache
from PySide6.QtCore import QEvent, Qt, QRectF, QRect
from PySide6.QtGui import QPainter, QColor, QPen, QPixmap, QIcon
from .icons import line_icon as icon
from ..core.control_palette import widget_tokens


@lru_cache(maxsize=1)
def _standalone_colors():
    from ..core.theme import load_style
    from ..core.control_palette import resolve
    return resolve(load_style("light")[1], {})


def tick(state, tokens=None):
    tokens = tokens or _standalone_colors()
    pm=QPixmap(36,36)
    pm.fill(Qt.transparent)
    p=QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setBrush(QColor(tokens["filter_check_bg" if state else "input_bg"]))
    p.setPen(QPen(QColor(tokens["filter_check_bg" if state else "input_border"]),2))
    p.drawRoundedRect(QRectF(2,2,32,32),7,7)
    if state:
        icon("check" if state==1 else "dash",tokens["filter_check_mark"],16).paint(p,QRect(1,1,34,34))
    p.end()
    pm.setDevicePixelRatio(2)
    return QIcon(pm)

from PySide6.QtWidgets import QToolButton, QSizeGrip, QLineEdit

class FilterInput(QLineEdit):
    """Keep QLineEdit's clear-button API with the grid's compact visual."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self._clear_enabled = True
        self.customClear = Clear(self)

    def isClearButtonEnabled(self):
        return self._clear_enabled

    def setClearButtonEnabled(self, enabled):
        self._clear_enabled = bool(enabled)
        self.customClear.sync(self.text())


class Clear(QToolButton):
    def __init__(self,edit):
        super().__init__(edit)
        self.setFixedSize(20,20)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.NoFocus)
        self.setToolTip("Limpiar texto")
        self.setAccessibleName("Limpiar texto")
        self.clicked.connect(edit.clear)
        self.clicked.connect(self.focus_edit)
        edit.installEventFilter(self)
        edit.textChanged.connect(self.sync)
        self.sync(edit.text())
    def focus_edit(self):
        self.parent().setFocus()
    def sync(self,text):
        if not self.parent().isClearButtonEnabled():
            text = ""
        self.parent().setTextMargins(0,0,22 if text else 0,0)
        self.setVisible(bool(text))
        self.raise_()
    def eventFilter(self,obj,event):
        if event.type()==QEvent.Resize:
            self.move(obj.width()-22,(obj.height()-20)//2)
        return False
    def paintEvent(self,event):
        t = widget_tokens(self)
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(t.get("accent_soft" if self.underMouse() else "op_bg", self.palette().base().color())))
        p.drawEllipse(QRectF(1.5,1.5,17,17))
        p.setPen(QPen(QColor(t.get("accent" if self.underMouse() else "muted", self.palette().text().color())),1.5,Qt.SolidLine,Qt.RoundCap))
        p.drawLine(7,7,13,13)
        p.drawLine(7,13,13,7)
        p.end()

class Grip(QSizeGrip):
    def paintEvent(self,event):
        t = widget_tokens(self)
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(t.get("accent" if self.underMouse() else "popup_grip", self.palette().text().color())),1.4,Qt.SolidLine,Qt.RoundCap))
        for i in (4,8,12):
            p.drawLine(15-i,15,15,15-i)
        p.end()
