from typing import Dict
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QPainter, QPen, QColor, QIcon, QPixmap, QPainterPath


def draw_checkbox(painter: QPainter, rect: QRectF, state, tokens: Dict[str, str],
                  enabled: bool = True):
    """Draw a themed checkbox (``state``: Qt.CheckState) inside ``rect``."""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    checked = state == Qt.CheckState.Checked
    partial = state == Qt.CheckState.PartiallyChecked
    accent = QColor(tokens.get("accent", "#2563eb"))
    border = QColor(tokens.get("input_border", "#d5dbe4"))
    fill = QColor(tokens.get("input_bg", "#ffffff"))
    mark = QColor(tokens.get("accent_text", "#ffffff"))
    if checked or partial:
        fill, border = accent, accent
    if not enabled:
        for c in (fill, border, mark):
            c.setAlphaF(0.45)
    box = rect.adjusted(0.5, 0.5, -0.5, -0.5)
    painter.setPen(QPen(border, 1.0))
    painter.setBrush(fill)
    painter.drawRoundedRect(box, 3.5, 3.5)
    if checked:
        pen = QPen(mark, 1.8)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        path = QPainterPath()
        w, h = box.width(), box.height()
        path.moveTo(box.left() + w * 0.25, box.top() + h * 0.52)
        path.lineTo(box.left() + w * 0.43, box.top() + h * 0.70)
        path.lineTo(box.left() + w * 0.76, box.top() + h * 0.32)
        painter.drawPath(path)
    elif partial:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(mark)
        w, h = box.width(), box.height()
        painter.drawRoundedRect(QRectF(box.left() + w * 0.25, box.center().y() - 1.0,
                                       w * 0.5, 2.0), 1.0, 1.0)
    painter.restore()


def glyph(kind):
    pix = QPixmap(40, 40)
    pix.fill(Qt.transparent)
    pix.setDevicePixelRatio(2)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QPen(QColor("#52769f" if kind in ("person", "search") else "#326ad5"), 1.45,
                  Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    if kind == "search":
        p.drawEllipse(QRectF(3, 3, 11, 11))
        p.drawLine(13, 13, 17, 17)
    elif kind == "person":
        p.drawEllipse(QRectF(7, 2, 6, 6))
        p.drawArc(QRectF(4, 11, 12, 12), 0, 180*16)
    elif kind == "root":
        p.drawRoundedRect(QRectF(4, 2, 12, 16), 2, 2)
        for y in (6, 10, 14):
            p.drawLine(7, y, 8, y)
            p.drawLine(12, y, 13, y)
    elif kind == "access":
        p.drawEllipse(QRectF(2, 8, 9, 9))
        p.drawLine(10, 10, 17, 3)
        p.drawLine(14, 6, 17, 9)
    else:
        p.setBrush(QColor("#e5efff"))
        p.drawRoundedRect(QRectF(2, 4, 8, 7), 1.5, 1.5)
        p.drawRoundedRect(QRectF(2, 6, 16, 10), 1.5, 1.5)
    p.end()
    return QIcon(pix)
