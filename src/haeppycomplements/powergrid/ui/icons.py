"""Small icon and painting helpers (no image files are written to disk)."""

import logging
import os
import re
from typing import Dict, Optional, Tuple

from PySide6.QtCore import QByteArray, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap

try:  # QtSvg is optional: menus simply have no icons without it.
    from PySide6.QtSvg import QSvgRenderer
except ImportError:  # pragma: no cover
    QSvgRenderer = None

log = logging.getLogger("haeppycomplements.powergrid")

RESOURCES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "resources")
_COLOR_ATTR_RE = re.compile(r'(fill|stroke)="#[0-9a-fA-F]{3,8}"')
_icon_cache: Dict[Tuple[str, str], QIcon] = {}


def svg_icon(name: str, color: str, size: int = 16) -> QIcon:
    """Icon from ``resources/<name>`` with its fill/stroke colors replaced.

    The recoloring happens in memory, so the icon follows the theme tokens.
    Returns an empty icon when QtSvg is not available.
    """
    key = (name, color)
    icon = _icon_cache.get(key)
    if icon is not None:
        return icon
    icon = QIcon()
    if QSvgRenderer is not None:
        path = os.path.join(RESOURCES_DIR, name)
        try:
            with open(path, "r", encoding="utf-8") as fh:
                text = fh.read()
            text = _COLOR_ATTR_RE.sub(lambda m: f'{m.group(1)}="{color}"', text)
            if "fill=" not in text and "stroke=" not in text:
                text = text.replace("<svg", f'<svg fill="{color}"', 1)
            renderer = QSvgRenderer(QByteArray(text.encode("utf-8")))
            if renderer.isValid():
                dpr = 2
                pm = QPixmap(size * dpr, size * dpr)
                pm.fill(Qt.GlobalColor.transparent)
                painter = QPainter(pm)
                renderer.render(painter)
                painter.end()
                pm.setDevicePixelRatio(dpr)
                icon = QIcon(pm)
        except OSError as exc:
            log.warning("Cannot load icon %s: %s", name, exc)
    _icon_cache[key] = icon
    return icon


def chevron_icon(color: str, size: int = 16, up: bool = False) -> QIcon:
    """Chevron-down (or up) drawn with QPainter."""
    dpr = 2
    pm = QPixmap(size * dpr, size * dpr)
    pm.fill(Qt.GlobalColor.transparent)
    pm.setDevicePixelRatio(dpr)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    pen = QPen(QColor(color), 1.8)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    cx, cy = size / 2.0, size / 2.0
    d = size * 0.22
    sign = -1 if up else 1
    path = QPainterPath()
    path.moveTo(cx - d * 1.4, cy - sign * d * 0.6)
    path.lineTo(cx, cy + sign * d * 0.8)
    path.lineTo(cx + d * 1.4, cy - sign * d * 0.6)
    painter.drawPath(path)
    painter.end()
    return QIcon(pm)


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


def draw_sort_arrow(painter: QPainter, x: float, cy: float, descending: bool,
                    color: QColor, size: float = 9.0):
    """Small vertical arrow (up for ascending) with its left edge at ``x``."""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    pen = QPen(color, 1.5)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    cx = x + size / 2.0
    top, bottom = cy - size / 2.0, cy + size / 2.0
    painter.drawLine(QPointF(cx, top), QPointF(cx, bottom))
    head = size * 0.38
    if descending:
        painter.drawLine(QPointF(cx, bottom), QPointF(cx - head, bottom - head))
        painter.drawLine(QPointF(cx, bottom), QPointF(cx + head, bottom - head))
    else:
        painter.drawLine(QPointF(cx, top), QPointF(cx - head, top + head))
        painter.drawLine(QPointF(cx, top), QPointF(cx + head, top + head))
    painter.restore()
