"""Filter operators, text parsing and compiled predicates for PowerGrid.

A filter written in a header box is parsed **once** into a
:class:`CompiledFilter`.  At refresh time ``CompiledFilter.matcher(cache)``
binds it to the per-column caches of the model (see ``ColumnCache`` in
``model.py``) and returns a plain ``row -> bool`` function that only reads
lists: no ``QModelIndex.data`` calls are needed while filtering.

Rules (see the 2.0 specification):

* text comparison is case and accent insensitive;
* values are separated by ``;``; positive operators accept a row when **any**
  value matches, negative operators only when **no** value matches;
* ``between`` needs exactly two values, otherwise the filter is inactive and
  flagged ``invalid``;
* number and date columns compare typed values for ``eq``, ``ne``, ``gt``,
  ``ge``, ``lt``, ``le`` and ``between``; the text operators use the
  displayed text.
"""

import operator as _op
import unicodedata
from functools import lru_cache
from typing import Callable, List, Optional, Tuple

from .formatting import parse_date_period, parse_number

# (code, symbol, Spanish label) in menu order.
OPERATORS: List[Tuple[str, str, str]] = [
    ("contains", "≈", "Contiene"),
    ("not_contains", "!≈", "No contiene"),
    ("starts", "a…", "Empieza por"),
    ("ends", "…a", "Termina en"),
    ("not_starts", "!a…", "No empieza por"),
    ("not_ends", "!…a", "No termina en"),
    ("eq", "=", "Es igual a"),
    ("ne", "≠", "No es igual a"),
    ("gt", ">", "Es mayor que"),
    ("ge", "≥", "Es mayor o igual que"),
    ("lt", "<", "Es menor que"),
    ("le", "≤", "Es menor o igual que"),
    ("between", "[ ]", "Está entre"),
]
OPERATOR_CODES = tuple(code for code, _s, _l in OPERATORS)
OPERATOR_SYMBOLS = {code: sym for code, sym, _l in OPERATORS}
OPERATOR_LABELS = {code: label for code, _s, label in OPERATORS}
# A separator is drawn in the operator menu after these operators.
SEPARATOR_AFTER = ("not_contains", "not_ends", "ne", "le")
NEGATIVE_OPERATORS = ("not_contains", "not_starts", "not_ends", "ne")
_POSITIVE_BASE = {"not_contains": "contains", "not_starts": "starts",
                  "not_ends": "ends", "ne": "eq"}

INVALID_BETWEEN_TIP = "Escribe dos valores separados por ; (por ejemplo 2026; 2027)"
MULTI_VALUE_HINT = "Varios valores: sepáralos con ;"

# Accepted spellings from PowerGrid 1.0 and plain symbols.
_ALIASES = {
    "=": "eq", "==": "eq", "!=": "ne", "<>": "ne", ">": "gt", ">=": "ge",
    "<": "lt", "<=": "le", "not contains": "not_contains",
}


def normalize_operator(code: str) -> str:
    """Map legacy spellings (``">="``) to the 2.0 operator codes."""
    return _ALIASES.get(code, code)


def default_operator(col_type: str) -> str:
    if col_type in ("number", "date", "datetime"):
        return "ge"
    return "contains"


# ---------------------------------------------------------------------------
# Text folding
# ---------------------------------------------------------------------------
@lru_cache(maxsize=262144)
def fold(text: str) -> str:
    """Lower-case ``text`` and strip accents (``"Martín"`` -> ``"martin"``)."""
    if text.isascii():
        return text.lower()
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(c for c in decomposed if not unicodedata.combining(c)).casefold()


def split_values(text: str) -> List[str]:
    """Split a filter text on ``;`` ignoring blanks and empty parts."""
    return [p.strip() for p in (text or "").split(";") if p.strip()]


# ---------------------------------------------------------------------------
# Compiled filters
# ---------------------------------------------------------------------------
class CompiledFilter:
    """Parsed form of ``(operator, text)`` for one column."""

    __slots__ = ("operator", "text", "invalid", "active", "_builder")

    def __init__(self, operator: str, text: str, invalid: bool, active: bool,
                 builder: Optional[Callable]):
        self.operator = operator
        self.text = text
        self.invalid = invalid      # between without exactly two values
        self.active = active        # False -> every row passes
        self._builder = builder

    def matcher(self, cache) -> Callable[[int], bool]:
        """Bind to a ``ColumnCache`` and return ``row -> bool``."""
        if self._builder is None:
            return _always
        return self._builder(cache)


def _always(_row: int) -> bool:
    return True


def _never(_row: int) -> bool:
    return False


_CMP = {"gt": _op.gt, "ge": _op.ge, "lt": _op.lt, "le": _op.le}
_NUM_TOL = 1e-9


def _text_builder(base: str, value: str) -> Callable:
    needle = fold(value)

    if base == "contains":
        def build(c):
            folded = c.folded
            return lambda r: needle in folded[r]
    elif base == "starts":
        def build(c):
            folded = c.folded
            return lambda r: folded[r].startswith(needle)
    else:  # ends
        def build(c):
            folded = c.folded
            return lambda r: folded[r].endswith(needle)
    return build


def _typed_builder(base: str, value: str, col_type: str, parser=parse_number) -> Callable:
    """eq / gt / ge / lt / le against a single typed value."""
    if col_type == "number":
        number = parser(value)
        if number is None:
            return lambda c: _never
        if base == "eq":
            def build(c):
                nums = c.num

                def match(r):
                    x = nums[r]
                    return x is not None and abs(x - number) <= _NUM_TOL * max(1.0, abs(number))
                return match
        else:
            cmp = _CMP[base]

            def build(c):
                nums = c.num
                return lambda r: nums[r] is not None and cmp(nums[r], number)
        return build

    if col_type in ("date", "datetime"):
        period = parse_date_period(value)
        if period is None:
            return lambda c: _never
        lo, hi = period
        if base == "eq":
            def build(c):
                days = c.day
                return lambda r: days[r] is not None and lo <= days[r] <= hi
        elif base == "gt":
            def build(c):
                days = c.day
                return lambda r: days[r] is not None and days[r] > hi
        elif base == "ge":
            def build(c):
                days = c.day
                return lambda r: days[r] is not None and days[r] >= lo
        elif base == "lt":
            def build(c):
                days = c.day
                return lambda r: days[r] is not None and days[r] < lo
        else:  # le
            def build(c):
                days = c.day
                return lambda r: days[r] is not None and days[r] <= hi
        return build

    # text, badge, combo: compare folded text
    target = fold(value)
    if base == "eq":
        def build(c):
            folded = c.folded
            return lambda r: folded[r] == target
    else:
        cmp = _CMP[base]

        def build(c):
            folded = c.folded
            return lambda r: folded[r] != "" and cmp(folded[r], target)
    return build


def _between_builder(values: List[str], col_type: str, parser=parse_number) -> Callable:
    a, b = values
    if col_type == "number":
        na, nb = parser(a), parser(b)
        if na is None or nb is None:
            return lambda c: _never
        lo, hi = (na, nb) if na <= nb else (nb, na)

        def build(c):
            nums = c.num
            return lambda r: nums[r] is not None and lo <= nums[r] <= hi
        return build
    if col_type in ("date", "datetime"):
        pa, pb = parse_date_period(a), parse_date_period(b)
        if pa is None or pb is None:
            return lambda c: _never
        dlo, dhi = min(pa[0], pb[0]), max(pa[1], pb[1])

        def build(c):
            days = c.day
            return lambda r: days[r] is not None and dlo <= days[r] <= dhi
        return build
    fa, fb = fold(a), fold(b)
    slo, shi = (fa, fb) if fa <= fb else (fb, fa)

    def build(c):
        folded = c.folded
        return lambda r: folded[r] != "" and slo <= folded[r] <= shi
    return build


def compile_filter(operator: str, text: str, col_type: str = "text",
                   fmt: Optional[str] = None, *, parser=parse_number) -> CompiledFilter:
    """Parse a filter once.  ``fmt`` is reserved for future typed parsing."""
    op = normalize_operator(operator)
    if op not in OPERATOR_CODES:
        raise ValueError(f"Unknown filter operator {operator!r}")
    values = split_values(text)
    if not values:
        return CompiledFilter(op, text, False, False, None)

    if op == "between":
        if len(values) != 2:
            return CompiledFilter(op, text, True, False, None)
        builder = _between_builder(values, col_type, parser)
        return CompiledFilter(op, text, False, True, builder)

    negative = op in NEGATIVE_OPERATORS
    base = _POSITIVE_BASE.get(op, op)
    if base in ("contains", "starts", "ends"):
        singles = [_text_builder(base, v) for v in values]
    else:
        singles = [_typed_builder(base, v, col_type, parser) for v in values]

    def builder(cache):
        fns = [b(cache) for b in singles]
        if len(fns) == 1:
            f = fns[0]
            if negative:
                return lambda r: not f(r)
            return f
        if negative:
            return lambda r: not any(f(r) for f in fns)
        return lambda r: any(f(r) for f in fns)

    return CompiledFilter(op, text, False, True, builder)
