"""Number and date parsing and display for PowerGrid (es_CO conventions).

Pure Python: nothing here depends on Qt, so the functions are cheap to call
while building the per-column caches of the model.

* Numbers are shown with "." as thousands separator and "," as decimal
  separator (``1.500,50``).  Patterns follow the Excel style:
  ``#,##0.00``, ``#,##0``, ``$#,##0``, ``0.0%``.
* Dates use Qt-like tokens (``dd/MM/yyyy``); datetimes default to
  ``dd/MM/yyyy h:mm a`` which renders ``02/12/2026 3:05 p. m.``.
"""

import calendar
import math
import datetime as _dt
import re
from decimal import ROUND_HALF_UP, Decimal
from typing import Callable, Dict, List, Optional, Tuple

DEFAULT_NUMBER_FORMAT = "#,##0.00"
DEFAULT_DATE_FORMAT = "dd/MM/yyyy"
DEFAULT_DATETIME_FORMAT = "dd/MM/yyyy h:mm a"

MONTH_NAMES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
               "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
MONTH_ABBR = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep",
              "oct", "nov", "dic"]
DAY_NAMES = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado",
             "domingo"]
DAY_ABBR = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]


# ---------------------------------------------------------------------------
# Numbers
# ---------------------------------------------------------------------------
class NumberFormat:
    """Compiled number pattern such as ``$#,##0.00`` or ``0.0%``."""

    def __init__(self, pattern: Optional[str] = None):
        pattern = pattern or DEFAULT_NUMBER_FORMAT
        self.pattern = pattern
        start = None
        end = None
        for i, ch in enumerate(pattern):
            if ch in "#0":
                if start is None:
                    start = i
                end = i + 1
        if start is None:
            # No digit placeholder: treat the whole text as a suffix.
            start = end = 0
        # The numeric part also covers "," and "." between placeholders.
        self.prefix = pattern[:start].replace("'", "").replace('"', "")
        numeric = pattern[start:end]
        self.suffix = pattern[end:].replace("'", "").replace('"', "")
        integer_part, _, decimal_part = numeric.partition(".")
        self.decimals = decimal_part.count("0")
        self.grouping = "," in integer_part
        self.scale = 100.0 if "%" in (self.prefix + self.suffix) else 1.0
        self._quantum = Decimal(1).scaleb(-self.decimals)

    def format(self, value: float) -> str:
        v = value * self.scale
        decimals = self.decimals
        try:
            # Round half up (as Excel does) instead of binary round-half-even.
            exact = Decimal(repr(abs(v))).quantize(self._quantum, rounding=ROUND_HALF_UP)
            body = f"{exact:,.{decimals}f}" if self.grouping else f"{exact:.{decimals}f}"
            negative = v < 0 and exact != 0
        except (ArithmeticError, ValueError):   # inf, nan or huge numbers
            body = f"{abs(v):,.{decimals}f}" if self.grouping else f"{abs(v):.{decimals}f}"
            negative = v < 0
        # Swap separators: 1,234.50 -> 1.234,50
        body = body.replace(",", "\x00").replace(".", ",").replace("\x00", ".")
        return ("-" if negative else "") + self.prefix + body + self.suffix


_number_formats: Dict[str, NumberFormat] = {}


def get_number_format(pattern: Optional[str]) -> NumberFormat:
    key = pattern or DEFAULT_NUMBER_FORMAT
    fmt = _number_formats.get(key)
    if fmt is None:
        fmt = _number_formats[key] = NumberFormat(key)
    return fmt


def format_number(value: float, pattern: Optional[str] = None) -> str:
    """Format ``value`` with an Excel-like pattern using es_CO separators."""
    return get_number_format(pattern).format(value)


def finite_number(value):
    number = to_float(value)
    return number if number is not None and math.isfinite(number) else None


def to_float(value) -> Optional[float]:
    """Convert a cell value to float (numbers, Decimal, numeric text)."""
    cls = value.__class__
    if cls is float:
        return value if value == value else None  # NaN -> empty
    if cls is int:
        return float(value)
    if value is None or cls is bool:
        return None
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        return parse_number(value)
    return None


_NUMBER_CLEAN_RE = re.compile(r"[\s$% ]")


def parse_number(text) -> Optional[float]:
    """Parse numbers typed in Colombian or English style.

    Accepts ``1.500,5``, ``1500,5``, ``1500.5``, ``1,500.5``, ``$1.500``.
    When only one kind of separator is present the rules are:

    * several occurrences of the same separator -> thousands separator;
    * a single ``,`` -> decimal separator (es_CO);
    * a single ``.`` followed by exactly three digits, after a 1-3 digit
      non-zero head -> thousands separator (``1.500``); otherwise decimal.
    """
    if text is None:
        return None
    s = _NUMBER_CLEAN_RE.sub("", str(text))
    if not s:
        return None
    sign = 1.0
    if s.startswith("(") and s.endswith(")"):
        s = s[1:-1]
        sign = -1.0
    if s.startswith("-"):
        sign = -sign
        s = s[1:]
    elif s.startswith("+"):
        s = s[1:]
    if not s or not re.match(r"^[\d.,]*\d$", s):
        return None
    has_dot = "." in s
    has_comma = "," in s
    try:
        if has_dot and has_comma:
            if s.rfind(",") > s.rfind("."):
                s = s.replace(".", "").replace(",", ".")
            else:
                s = s.replace(",", "")
        elif has_comma:
            if s.count(",") > 1:
                s = s.replace(",", "")
            else:
                s = s.replace(",", ".")
        elif has_dot:
            head, _, tail = s.partition(".")
            if s.count(".") > 1:
                s = s.replace(".", "")
            elif len(tail) == 3 and 1 <= len(head) <= 3 and head != "0":
                s = head + tail
        return sign * float(s)
    except ValueError:
        return None


# ---------------------------------------------------------------------------
# Dates
# ---------------------------------------------------------------------------
_TOKEN_RE = re.compile(
    r"yyyy|yy|MMMM|MMM|MM|M|dddd|ddd|dd|d|HH|H|hh|h|mm|m|ss|s|AP|ap|A|a|'[^']*'")

_AMPM_RE = r"(?P<{name}>[aApP]\.?\s?[mM]\.?)"


def _meridiem(hour: int, upper: bool) -> str:
    text = "a. m." if hour < 12 else "p. m."
    return text.upper() if upper else text


class DateFormat:
    """Compiled Qt-style date/time pattern with formatting and parsing."""

    def __init__(self, pattern: str):
        self.pattern = pattern
        self._parts: List[Tuple[str, str]] = []  # (kind, text)
        pos = 0
        for m in _TOKEN_RE.finditer(pattern):
            if m.start() > pos:
                self._parts.append(("lit", pattern[pos:m.start()]))
            tok = m.group(0)
            if tok.startswith("'"):
                self._parts.append(("lit", tok[1:-1]))
            else:
                self._parts.append(("tok", tok))
            pos = m.end()
        if pos < len(pattern):
            self._parts.append(("lit", pattern[pos:]))
        self.has_time = any(k == "tok" and t[0] in "HhmsaA" and t not in ("MM", "M")
                            for k, t in self._parts)
        self._regex = None
        self._regex_ready = False

    # -- formatting --------------------------------------------------
    def format(self, d) -> str:
        out = []
        for kind, text in self._parts:
            if kind == "lit":
                out.append(text)
                continue
            if text == "yyyy":
                out.append(f"{d.year:04d}")
            elif text == "yy":
                out.append(f"{d.year % 100:02d}")
            elif text == "MMMM":
                out.append(MONTH_NAMES[d.month - 1])
            elif text == "MMM":
                out.append(MONTH_ABBR[d.month - 1])
            elif text == "MM":
                out.append(f"{d.month:02d}")
            elif text == "M":
                out.append(str(d.month))
            elif text == "dddd":
                out.append(DAY_NAMES[d.weekday()])
            elif text == "ddd":
                out.append(DAY_ABBR[d.weekday()])
            elif text == "dd":
                out.append(f"{d.day:02d}")
            elif text == "d":
                out.append(str(d.day))
            else:
                hour = getattr(d, "hour", 0)
                minute = getattr(d, "minute", 0)
                second = getattr(d, "second", 0)
                if text == "HH":
                    out.append(f"{hour:02d}")
                elif text == "H":
                    out.append(str(hour))
                elif text in ("hh", "h"):
                    h12 = hour % 12 or 12
                    out.append(f"{h12:02d}" if text == "hh" else str(h12))
                elif text == "mm":
                    out.append(f"{minute:02d}")
                elif text == "m":
                    out.append(str(minute))
                elif text == "ss":
                    out.append(f"{second:02d}")
                elif text == "s":
                    out.append(str(second))
                elif text in ("a", "ap"):
                    out.append(_meridiem(hour, False))
                elif text in ("A", "AP"):
                    out.append(_meridiem(hour, True))
        return "".join(out)

    # -- parsing -----------------------------------------------------
    def _build_regex(self):
        self._regex_ready = True
        pieces = []
        names = []
        for i, (kind, text) in enumerate(self._parts):
            if kind == "lit":
                lit = re.escape(text).replace(r"\ ", r"\s*")
                pieces.append(lit)
                continue
            name = f"g{i}"
            names.append((name, text))
            if text == "yyyy":
                pieces.append(f"(?P<{name}>\\d{{4}})")
            elif text == "yy":
                pieces.append(f"(?P<{name}>\\d{{2}})")
            elif text in ("MMMM", "MMM", "dddd", "ddd"):
                pieces.append(f"(?P<{name}>[^\\W\\d_]+)")
            elif text[0] in "AaPp" and text in ("a", "ap", "A", "AP"):
                pieces.append(_AMPM_RE.format(name=name))
            else:
                pieces.append(f"(?P<{name}>\\d{{1,2}})")
        try:
            self._regex = re.compile("^\\s*" + "".join(pieces) + "\\s*$")
        except re.error:
            self._regex = None
        self._names = names

    def parse(self, text: str) -> Optional[_dt.datetime]:
        if not self._regex_ready:
            self._build_regex()
        if self._regex is None:
            return None
        m = self._regex.match(text)
        if not m:
            return None
        year, month, day = None, None, None
        hour, minute, second = 0, 0, 0
        pm = None
        for name, tok in self._names:
            val = m.group(name)
            if tok == "yyyy":
                year = int(val)
            elif tok == "yy":
                year = 2000 + int(val)
            elif tok in ("MM", "M"):
                month = int(val)
            elif tok in ("MMMM", "MMM"):
                low = val.lower()
                table = MONTH_NAMES if tok == "MMMM" else MONTH_ABBR
                if low in table:
                    month = table.index(low) + 1
                else:
                    return None
            elif tok in ("dd", "d"):
                day = int(val)
            elif tok in ("HH", "H", "hh", "h"):
                hour = int(val)
            elif tok in ("mm", "m"):
                minute = int(val)
            elif tok in ("ss", "s"):
                second = int(val)
            elif tok in ("a", "ap", "A", "AP"):
                pm = val.lower().startswith("p")
        if year is None or month is None or day is None:
            return None
        if pm is not None:
            hour = hour % 12 + (12 if pm else 0)
        try:
            return _dt.datetime(year, month, day, hour, minute, second)
        except ValueError:
            return None


_date_formats: Dict[str, DateFormat] = {}


def get_date_format(pattern: Optional[str]) -> DateFormat:
    key = pattern or DEFAULT_DATE_FORMAT
    fmt = _date_formats.get(key)
    if fmt is None:
        fmt = _date_formats[key] = DateFormat(key)
    return fmt


_DAY_FIRST_RE = re.compile(r"^(\d{1,2})[/\-.](\d{1,2})[/\-.](\d{4})(?:[ T]+(.+))?$")
_ISO_RE = re.compile(r"^(\d{4})-(\d{1,2})-(\d{1,2})(?:[ T]+(.+))?$")
_TIME_RE = re.compile(
    r"^(\d{1,2}):(\d{2})(?::(\d{2}))?(?:\.\d+)?\s*([aApP]\.?\s?[mM]\.?)?$")


def _parse_time(text: Optional[str]):
    if not text:
        return 0, 0, 0
    m = _TIME_RE.match(text.strip().rstrip("Z"))
    if not m:
        return None
    hour, minute = int(m.group(1)), int(m.group(2))
    second = int(m.group(3) or 0)
    ampm = m.group(4)
    if ampm:
        hour = hour % 12 + (12 if ampm.lower().startswith("p") else 0)
    return hour, minute, second


def _parse_generic(text: str) -> Optional[_dt.datetime]:
    m = _DAY_FIRST_RE.match(text)
    if m:
        day, month, year = int(m.group(1)), int(m.group(2)), int(m.group(3))
        rest = m.group(4)
    else:
        m = _ISO_RE.match(text)
        if not m:
            return None
        year, month, day = int(m.group(1)), int(m.group(2)), int(m.group(3))
        rest = m.group(4)
    t = _parse_time(rest)
    if t is None:
        return None
    try:
        return _dt.datetime(year, month, day, *t)
    except ValueError:
        return None


def parse_datetime(value, fmt: Optional[str] = None) -> Optional[_dt.datetime]:
    """Convert ``date``/``datetime``/``str`` to ``datetime`` (None if invalid)."""
    if value is None:
        return None
    if isinstance(value, _dt.datetime):
        return value
    if isinstance(value, _dt.date):
        return _dt.datetime(value.year, value.month, value.day)
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text:
        return None
    if fmt:
        parsed = get_date_format(fmt).parse(text)
        if parsed is not None:
            return parsed
    return _parse_generic(text)


def parse_date(value, fmt: Optional[str] = None) -> Optional[_dt.date]:
    """Convert to ``date`` (time part dropped); None if not a date."""
    dt = parse_datetime(value, fmt)
    return dt.date() if dt is not None else None


def format_date(value, fmt: Optional[str] = None) -> str:
    return get_date_format(fmt or DEFAULT_DATE_FORMAT).format(value)


def format_datetime(value, fmt: Optional[str] = None) -> str:
    return get_date_format(fmt or DEFAULT_DATETIME_FORMAT).format(value)


def date_ordinal(value) -> int:
    """Day number (``date.toordinal``) of a date or datetime."""
    return value.toordinal()


def datetime_sort_value(dt: _dt.datetime) -> float:
    """Sortable float: day ordinal plus the fraction of the day."""
    return dt.toordinal() + (dt.hour * 3600 + dt.minute * 60 + dt.second) / 86400.0


_YEAR_ONLY_RE = re.compile(r"^(\d{4})$")
_MONTH_YEAR_RE = re.compile(r"^(\d{1,2})[/\-.](\d{4})$")
_YEAR_MONTH_RE = re.compile(r"^(\d{4})-(\d{1,2})$")


def parse_date_period(text: str) -> Optional[Tuple[int, int]]:
    """Parse a possibly partial date typed in a filter box.

    Returns ``(first_ordinal, last_ordinal)`` of the period it denotes:
    ``"2026"`` is the whole year, ``"03/2026"`` the whole month and a full date
    a single day.  ``None`` when the text is not a date.
    """
    s = (text or "").strip()
    if not s:
        return None
    try:
        m = _YEAR_ONLY_RE.match(s)
        if m:
            year = int(m.group(1))
            return (_dt.date(year, 1, 1).toordinal(),
                    _dt.date(year, 12, 31).toordinal())
        m = _MONTH_YEAR_RE.match(s)
        if m:
            return _month_period(int(m.group(2)), int(m.group(1)))
        m = _YEAR_MONTH_RE.match(s)
        if m:
            return _month_period(int(m.group(1)), int(m.group(2)))
    except ValueError:
        return None
    d = parse_date(s)
    if d is None:
        return None
    return d.toordinal(), d.toordinal()


def _month_period(year: int, month: int) -> Tuple[int, int]:
    last = calendar.monthrange(year, month)[1]
    return (_dt.date(year, month, 1).toordinal(),
            _dt.date(year, month, last).toordinal())


# ---------------------------------------------------------------------------
# Cell builders used by the model caches
# ---------------------------------------------------------------------------
def make_date_cell_builder(fmt: Optional[str], with_time: bool) -> Callable:
    """Return ``f(value) -> (display, day_ordinal, sort_value)`` for a column."""
    fmt = fmt or (DEFAULT_DATETIME_FORMAT if with_time else DEFAULT_DATE_FORMAT)
    formatter = get_date_format(fmt)
    date_only = get_date_format(DEFAULT_DATE_FORMAT)
    memo: Dict[object, tuple] = {}

    def build(value):
        try:
            cached = memo.get(value)
        except TypeError:  # unhashable
            cached = None
        if cached is not None:
            return cached
        dt = parse_datetime(value, fmt)
        if dt is None:
            result = ("" if value is None else str(value), None, None)
        elif with_time:
            pure_date = (isinstance(value, _dt.date)
                         and not isinstance(value, _dt.datetime))
            text = date_only.format(dt) if pure_date else formatter.format(dt)
            result = (text, dt.toordinal(), datetime_sort_value(dt))
        else:
            result = (formatter.format(dt), dt.toordinal(), float(dt.toordinal()))
        try:
            if len(memo) < 50000:
                memo[value] = result
        except TypeError:
            pass
        return result

    return build
