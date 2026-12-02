"""Operator popup of the filter boxes."""

from PySide6.QtCore import Signal
from PySide6.QtGui import QAction, QActionGroup
from PySide6.QtWidgets import QMenu

from ..core.filters import (
    MULTI_VALUE_HINT, OPERATORS, SEPARATOR_AFTER,
)


class OperatorMenu(QMenu):
    """One checkable action per operator, plus a hint footer.

    ``operatorSelected(code)`` is emitted when the user picks one.
    """

    operatorSelected = Signal(str)

    def __init__(self, current: str, parent=None):
        super().__init__(parent)
        self.setObjectName("PowerGridOperatorMenu")
        self._group = QActionGroup(self)
        self._group.setExclusive(True)
        self.operator_actions = {}
        for code, symbol, label in OPERATORS:
            action = QAction(f"{symbol} {label}", self)
            action.setCheckable(True)
            action.setData(code)
            action.setChecked(code == current)
            action.setToolTip(label)
            self._group.addAction(action)
            self.addAction(action)
            self.operator_actions[code] = action
            if code in SEPARATOR_AFTER:
                self.addSeparator()
        self.addSeparator()
        footer = self.addAction(MULTI_VALUE_HINT)
        footer.setEnabled(False)
        self._group.triggered.connect(self._on_triggered)

    def _on_triggered(self, action):
        self.operatorSelected.emit(action.data())
