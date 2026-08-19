"""Barra de resúmenes - Suma, conteo, promedio, min, max."""

from PySide6.QtWidgets import QWidget, QHBoxLayout, QLabel, QFrame
from PySide6.QtCore import Qt
from ..features.summaries import compute_summary, format_summary_value, label_for_operation


class SummaryBar(QFrame):
    """Barra que muestra resúmenes de columnas."""

    def __init__(self, columns, operations=None, custom_style=None, parent=None):
        super().__init__(parent)
        self._columns = columns
        self._operations = operations or []
        self._labels = {}

        self.setFrameShape(QFrame.Shape.NoFrame)
        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(8, 2, 8, 2)
        self._layout.setSpacing(12)

        self._build_labels()

    def _build_labels(self):
        """Construye las etiquetas de resumen."""
        for col_idx, col_def in enumerate(self._columns):
            if col_def.summary:
                lbl = QLabel("")
                self._labels[col_idx] = lbl
                self._layout.addWidget(lbl)

        self._layout.addStretch()

    def update(self, data):
        """Actualiza los resúmenes con los datos proporcionados."""
        results = compute_summary(data, self._columns, self._operations)

        for col_idx, col_results in results.items():
            if col_idx in self._labels:
                col_def = self._columns[col_idx]
                parts = []
                for op, val in col_results.items():
                    formatted = format_summary_value(val, op, col_def)
                    parts.append(f"{label_for_operation(op)}: {formatted}")
                self._labels[col_idx].setText(f"{col_def.summary_label}: {' | '.join(parts)}")

        # Ocultar labels sin datos
        for col_idx, lbl in self._labels.items():
            if col_idx not in results:
                lbl.setText("")

    def clear(self):
        for lbl in self._labels.values():
            lbl.setText("")