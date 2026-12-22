"""Index rules by affected column. Never scan records when installing rules."""
import operator
from dataclasses import fields, replace

from PySide6.QtGui import QColor

from .conditional_types import ConditionalRule, ConditionalStyle
from .validation import empty

_COMPARISONS = {name: getattr(operator, name) for name in ("eq", "ne", "gt", "ge", "lt", "le")}
_OPERATORS = set(_COMPARISONS) | {"contains", "between", "in", "empty", "not_empty", "custom"}
_PROPERTIES = tuple(f.name for f in fields(ConditionalStyle))


class ConditionalEngine:
    def __init__(self, columns, report_error):
        self.columns = dict(columns)
        self.report_error = report_error
        self.rules = {}
        self.by_column = {}

    def _checked(self, rule):
        if not isinstance(rule, ConditionalRule) or not isinstance(rule.style, ConditionalStyle):
            raise TypeError("Expected ConditionalRule with ConditionalStyle")
        if not isinstance(rule.name, str) or not rule.name.strip():
            raise ValueError("A rule needs a non-empty name")
        if rule.column not in self.columns:
            raise KeyError(rule.column)
        if rule.target not in ("cell", "row", "subtotal") or rule.operator not in _OPERATORS:
            raise ValueError(f"Invalid target or operator for {rule.name}")
        if not isinstance(rule.priority, int):
            raise TypeError("priority must be an integer")
        if not isinstance(rule.enabled, bool) or not isinstance(rule.stop_if_true, bool):
            raise TypeError("enabled and stop_if_true must be boolean")
        for name in ("bold", "italic", "underline", "strikeout"):
            value = getattr(rule.style, name)
            if value is not None and not isinstance(value, bool):
                raise TypeError(f"{name} must be boolean or None")
        if rule.compare_column is not None:
            if rule.compare_column not in self.columns:
                raise KeyError(rule.compare_column)
            if rule.value is not None or rule.operator not in _COMPARISONS:
                raise ValueError("compare_column requires a comparison without a fixed value")
        if rule.operator == "custom" and not callable(rule.condition):
            raise ValueError("custom requires condition(value, row)")
        if rule.condition is not None and rule.operator != "custom":
            raise ValueError("condition requires the custom operator")
        if (rule.operator in ("gt", "ge", "lt", "le", "contains")
                and rule.value is None and rule.compare_column is None):
            raise ValueError(f"{rule.operator} requires a reference")
        if rule.operator in ("between", "in"):
            if isinstance(rule.value, (str, bytes)) or rule.value is None:
                raise ValueError("Expected a collection of values")
            values = tuple(rule.value)
            if rule.operator == "between" and (len(values) != 2 or values[0] > values[1]):
                raise ValueError("between requires two ascending bounds")
            rule = replace(rule, value=values)
        for color in (rule.style.foreground, rule.style.background):
            if color is not None and not QColor(color).isValid():
                raise ValueError(f"Invalid color {color!r}")
        return rule

    def install(self, rules):
        # Build before swapping so invalid updates leave the current rules intact.
        checked = {}
        for rule in rules:
            rule = self._checked(rule)
            if rule.name in checked:
                raise ValueError(f"Duplicate rule: {rule.name}")
            checked[rule.name] = rule
        index = {}
        for rule in sorted(checked.values(), key=lambda r: r.priority, reverse=True):
            if rule.enabled:
                targets = self.columns.values() if rule.target == "row" else (self.columns[rule.column],)
                for col in targets:
                    index.setdefault(col, []).append(rule)
        self.rules = checked
        self.by_column = index

    def matches(self, rule, model, row, subtotals=None):
        if not rule.enabled or (rule.target == "subtotal") != (subtotals is not None):
            return False
        if subtotals is not None and rule.column not in subtotals:
            return False

        def read(key):
            if subtotals is not None:
                return subtotals.get(key)
            return model.interpreted(row, self.columns[key])

        value = read(rule.column)
        op = rule.operator
        try:
            if op == "custom":
                return bool(rule.condition(value, dict(subtotals) if subtotals is not None else model.interpreted_row(row)))
            if op == "empty":
                return empty(value)
            if op == "not_empty":
                return not empty(value)
            ref = rule.value
            if rule.compare_column is not None:
                ref = read(rule.compare_column)
            if op == "in":
                return value in ref
            if op in ("eq", "ne"):
                return bool(_COMPARISONS[op](value, ref))
            if value is None or ref is None:
                return False
            if op == "between":
                return ref[0] <= value <= ref[1]
            if op == "contains":
                return str(ref).casefold() in str(value).casefold()
            return bool(_COMPARISONS[op](value, ref))
        except Exception as exc:
            self.report_error(rule.name, row if subtotals is not None else model.row_key(row), str(exc))
            return False

    def matching(self, model, row, col, subtotals=None):
        for rule in self.by_column.get(col, ()):
            if self.matches(rule, model, row, subtotals):
                yield rule
                if rule.stop_if_true:
                    break

    def resolve(self, model, row, col, subtotals=None):
        result = {}
        for rule in self.matching(model, row, col, subtotals):
            for name in _PROPERTIES:
                value = getattr(rule.style, name)
                if value is not None:
                    result.setdefault(name, value)
        return ConditionalStyle(**result) if result else None
