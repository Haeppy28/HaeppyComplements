"""Serializable configuration shared by the two grids."""
from dataclasses import dataclass
from operator import add, sub, mul, truediv
from math import isfinite

OPERATIONS = {"divide": truediv, "multiply": mul, "add": add, "subtract": sub}
SYMBOLS = dict(zip(OPERATIONS, "÷×+−"))


@dataclass(frozen=True)
class SummaryCalculation:
    left: str
    operation: str
    right: str
    format: str = "number"
    decimals: int = 2

    def __post_init__(self):
        if not all(isinstance(k, str) and k for k in (self.left, self.right, self.operation)):
            raise ValueError("Invalid summary operands")
        if self.operation not in OPERATIONS or self.format not in ("percentage", "number"):
            raise ValueError("Invalid summary operation or format")
        if type(self.decimals) is not int or not 0 <= self.decimals <= 15:
            raise ValueError("decimals must be between 0 and 15")

    def evaluate(self, get):
        a, b = get(self.left), get(self.right)
        try:
            if not (isfinite(a) and isfinite(b)):
                return None
            result = OPERATIONS[self.operation](a, b)
            return result if isfinite(result) else None
        except (ArithmeticError, TypeError, ValueError):
            return None

    def display(self, value):
        if value is None:
            return "—"
        pct = self.format == "percentage"
        text = f"{value * (100 if pct else 1):,.{self.decimals}f}"
        return text.translate(str.maketrans(".,", ",.")) + (" %" if pct else "")

    def excel_format(self):
        return "#,##0" + ("." + "0"*self.decimals if self.decimals else "") + ("%" if self.format == "percentage" else "")


def decode_calculations(data):
    if not isinstance(data, dict):
        raise ValueError("summary_calculations")
    try:
        result = {key: SummaryCalculation(**cfg) for key, cfg in data.items()}
    except TypeError as exc:
        raise ValueError("summary_calculations") from exc
    for key, cfg in result.items():
        if not isinstance(key, str) or cfg.left in result or cfg.right in result:
            raise ValueError("Nested or cyclic summary")
    return result
