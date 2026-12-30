from dataclasses import dataclass
from math import isfinite
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor


@dataclass(frozen=True)
class ProgressStyle:
    minimum: float = 0
    maximum: float = 100
    color: str = "#5288EE"
    background: str = "#DCE6F4"
    show_value: bool = True
    use_conditional_color: bool = True

    def __post_init__(self):
        if not (isfinite(self.minimum) and isfinite(self.maximum) and self.minimum < self.maximum):
            raise ValueError("Intervalo de progreso inválido")
        if not all(QColor(c).isValid() for c in (self.color, self.background)):
            raise ValueError("Color de progreso inválido")

    def paint(self, p, box, value, style):
        try:
            fraction = (float(value) - self.minimum) / (self.maximum - self.minimum)
        except (TypeError, ValueError, OverflowError):
            return
        if not isfinite(fraction):
            return
        width = max(0, box.width() - (76 if self.show_value else 0))
        bar = QRectF(box.left(), box.center().y()-3, width, 7)
        p.setRenderHint(p.RenderHint.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(self.background))
        p.drawRoundedRect(bar, 3, 3)
        bar.setWidth(width * max(0, min(1, fraction)))
        color = style.foreground if style and self.use_conditional_color else None
        p.setBrush(QColor(color or self.color))
        p.drawRoundedRect(bar, 3, 3)
