"""Paint the upper levels without duplicating data, editors or table headers."""
import weakref

from PySide6.QtCore import QEvent, QRect, Qt
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import QToolTip, QWidget


class HeaderBands(QWidget):
    def __init__(self, grid):
        super().__init__(grid.table_view.parentWidget())
        self.grid = weakref.proxy(grid)
        self.keys = grid.column_keys()
        self.engine = None
        header = grid.header
        for signal in (header.sectionMoved, header.sectionResized, header.geometriesChanged,
                       grid.frozenColumnsChanged, grid.stateChanged,
                       grid.table_view.horizontalScrollBar().valueChanged):
            signal.connect(self.refresh)
        grid.table_view.viewport().installEventFilter(self)

    def configure(self, engine):
        self.engine = engine
        height = sum(h for _, h in engine.bands()) if engine else 0
        self.setFixedHeight(height)
        self.setVisible(height > 0)
        self.update()

    def refresh(self, *_):
        self.update()

    def eventFilter(self, obj, event):
        if event.type() in (QEvent.Resize, QEvent.Move):
            self.update()
        return False

    def fragments(self):
        if not self.engine:
            return
        grid = self.grid
        header = grid.header
        origin = header.viewport().mapTo(grid.table_view.parentWidget(), header.viewport().rect().topLeft()).x()
        edge = grid.table_view.frozen_width
        columns = list(header.band_columns(self.keys, origin, edge))
        top = 0
        for level, height in self.engine.bands():
            for key, _, left, right in self.engine.spans(columns, level):
                yield key, QRect(left, top, right - left, height)
            top += height

    def paintEvent(self, event):
        if not self.engine:
            return
        painter = QPainter(self)
        try:
            tokens = self.grid._tokens
            for key, rect in self.fragments():
                level, alternate = self.engine.colors[key]
                style = self.engine.styles[key]
                name = "band_top" if level == 1 else "band_sub"
                bg = tokens.get(name + ("_alt" if alternate else "_bg"), tokens.get("header_bg", "#eef5ff"))
                painter.fillRect(rect, QColor(style.background or bg))
                if style.bottom_border:
                    painter.fillRect(rect.left(), rect.bottom(), rect.width(), 1, QColor(style.bottom_border))
                if rect.width() <= 32:
                    continue
                font = self.font()
                if style.font_family:
                    font.setFamily(style.font_family)
                font.setPixelSize(style.font_size or 14)
                if style.bold is None:
                    font.setWeight(QFont.DemiBold)
                else:
                    font.setBold(style.bold)
                font.setItalic(bool(style.italic))
                painter.setFont(font)
                painter.setPen(QColor(style.foreground or tokens.get(name + "_text", "#345579")))
                align = {"left": Qt.AlignLeft, "right": Qt.AlignRight}.get(style.alignment, Qt.AlignHCenter)
                title = self.engine.groups[key].title
                text = painter.fontMetrics().elidedText(title, Qt.ElideRight, rect.width() - 12)
                painter.drawText(rect.adjusted(6, 0, -6, 0), align | Qt.AlignVCenter, text)
            if self.grid.frozen_count():
                self.grid._frozen_view.paint_band_divider(painter, self.height())
        finally:
            painter.end()

    def group_at(self, pos):
        return next((key for key, rect in self.fragments() if rect.contains(pos)), None)

    def event(self, event):
        if event.type() == QEvent.ToolTip:
            key = self.group_at(event.pos())
            if key:
                group = self.engine.groups[key]
                QToolTip.showText(event.globalPos(), group.tooltip or group.title, self)
                return True
        return super().event(event)

    def mousePressEvent(self, event):
        key = self.group_at(event.position().toPoint())
        if key and event.button() == Qt.LeftButton:
            self.grid.headerGroupClicked.emit(self.grid.get_header_group(key))
        else:
            super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event):
        key = self.group_at(event.position().toPoint())
        if key and event.button() == Qt.LeftButton:
            self.grid.headerGroupDoubleClicked.emit(self.grid.get_header_group(key))

    def contextMenuEvent(self, event):
        key = self.group_at(event.pos())
        if key:
            self.grid.headerGroupContextRequested.emit(self.grid.get_header_group(key), event.globalPos())
        else:
            event.ignore()
