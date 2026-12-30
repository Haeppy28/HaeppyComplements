"""Grid-independent calculated summary API."""
from dataclasses import asdict
from html import escape
from ..core.summary_types import SummaryCalculation, SYMBOLS, decode_calculations
from .summaries import BAR_LABELS


class CalculatedSummaries:
    def summary_calculation(self, key):
        self.column_def(key)
        return self._calculations.get(key)

    def set_summary_calculation(self, key, calculation):
        if not isinstance(calculation, SummaryCalculation):
            raise TypeError("Expected SummaryCalculation")
        sources = (calculation.left, calculation.right)
        if any(self.column_def(k).type != "number" for k in (key, *sources)):
            raise ValueError("Calculated summaries require numeric columns")
        if key in sources or any(k in self._calculations for k in sources) or any(
                key in (v.left, v.right) for v in self._calculations.values()):
            raise ValueError("Nested or cyclic summary")
        self._calculations[key] = calculation
        self._summary_ops.pop(key, None)
        self._calculation_changed()

    def clear_summary_calculation(self, key):
        if self.summary_calculation(key):
            del self._calculations[key]
            self._calculation_changed()

    def summary_raw_value(self, key):
        calc = self.summary_calculation(key)
        if calc:
            return calc.evaluate(self.summary_raw_value)
        op = self.summary_op(key)
        return self._raw_aggregate(key, op) if op else None

    def _save_calculations(self):
        return {k: asdict(v) for k, v in self._calculations.items()}

    def _restore_calculations(self, data):
        decoded = decode_calculations(data)
        self._calculations.clear()
        numeric = {c.key for c in self._columns if c.type == "number"}
        for key, calc in decoded.items():
            if {key, calc.left, calc.right} <= numeric:
                self.set_summary_calculation(key, calc)

    def _render_summary(self, i, key):
        cell = self._summary_bar.cells[i]
        calc = self._calculations.get(key)
        value = self.summary_value(key)
        if not calc:
            self._summary_bar.set_cell(i, self.summary_op(key), value)
            cell.setToolTip(cell.text() or "Elegir resumen")
            return
        def describe(k):
            return BAR_LABELS.get(self.summary_op(k), "Sin resumen") + " de " + self.column_def(k).title
        cell.setToolTip(escape(f"{describe(calc.left)} {SYMBOLS[calc.operation]} {describe(calc.right)}"))
        color = self._tokens.get("summary_calculation", "#205bc6" if self._tokens.get("surface")=="#ffffff" else self._tokens.get("accent","#94bfff"))
        cell.setText(f'<span style="color:{color}">ƒx &nbsp; <b>{value}</b></span>')

    def _calculation_menu(self, menu, key):
        from ..ui.menu_styles import clean
        from ..ui.summary_calculation_menu import Calculation
        from PySide6.QtCore import QPoint
        def show():
            cell = self._summary_bar.cells[self.column_keys().index(key)]
            self._calc_popup = Calculation(self, key)
            self._calc_popup.show_at(cell.mapToGlobal(QPoint(0, 0)), True)
        if self.column_def(key).type == "number":
            menu.addSeparator()
            action = menu.addAction("Resumen calculado…", show)
            action.setEnabled(not any(key in (v.left, v.right) for v in self._calculations.values()))
        clean(menu)
        if key in self._calculations:
            # The normal operation is empty, but the column has an active formula.
            bg = self._tokens.get("input_bg", "#ffffff")
            border = self._tokens.get("input_border", "#d5dbe4")
            menu.setStyleSheet(menu.styleSheet() + (
                "QMenu::indicator:checked { image:none; background:" + bg +
                ";border:1px solid " + border + "; }"))
        return menu
