"""Column definition for PowerGrid 2.0."""

from typing import Any, Callable, Dict, List, Optional

from .filters import OPERATOR_CODES, default_operator, normalize_operator
from .formatting import (
    DEFAULT_DATE_FORMAT, DEFAULT_DATETIME_FORMAT, DEFAULT_NUMBER_FORMAT,
)

COLUMN_TYPES = ("text", "number", "date", "datetime", "badge", "checkbox", "combo")
SUMMARY_OPS = ("count", "distinct", "sum", "avg", "min", "max")
BADGE_ROLES = ("success", "warning", "danger", "info", "muted", "accent")
ALIGNMENTS = ("left", "center", "right")


class ColumnDef:
    """Describes one column of a ``PowerGrid``.

    Args:
        key: dict key / attribute name of the row value; also used in the
            saved view state and in the public API (``set_filter("key", ...)``).
        title: header text (defaults to ``key``).
        type: ``"text"``, ``"number"``, ``"date"``, ``"datetime"``, ``"badge"``,
            ``"checkbox"`` or ``"combo"``.
        width: initial width in pixels.
        min_width: minimum width in pixels.
        stretch: the column takes the remaining width (use it on one column).
        visible: initial visibility.
        hideable: ``False`` keeps the column always visible (shown as
            " · fija" in the *Columnas* panel).
        is_key: the value of this column identifies the row in signals and
            lazy subtables.  Without any key column the source row index is
            used.
        format: number pattern (``"#,##0.00"`` default, ``"#,##0"``,
            ``"$#,##0"``, ``"0.0%"``), date pattern (``"dd/MM/yyyy"``) or
            datetime pattern (``"dd/MM/yyyy h:mm a"``).
        preserve_display: keep the original spelling of a parsed value.
        display_formatter: interpreted value -> display string, overriding preserve_display.
        sort_key: interpreted value -> comparable key, or None to sort last.
        value_parser: raw value -> interpreted value.
        alignment: ``None`` (by type), ``"left"``, ``"center"`` or ``"right"``.
        summary: default summary operation: ``None``, ``"count"``,
            ``"distinct"``, ``"sum"``, ``"avg"``, ``"min"`` or ``"max"``.
        filter: ``False`` removes the filter editor of the column.
        filter_operator: default operator code; ``None`` picks ``contains``
            for text-like columns and ``ge`` for numbers and dates.
        badges: for ``type="badge"``: ``{label: role}`` with roles ``success``,
            ``warning``, ``danger``, ``info``, ``muted`` or ``accent``.
        items: items of a ``type="combo"`` editor.
        editable: allow inline editing of the cells.
        foreground, background: fixed color or ``callable(values) -> color``
            where ``values`` is the list of the row's values.
        checkable: for ``type="checkbox"``: ``False`` makes the cells (and the
            header "select all" box) read-only.
        empty_text: text shown in empty cells (e.g. "Nunca"); filters, sorting
            and summaries still treat those cells as empty.
    """

    def __init__(
        self,
        key: str,
        title: Optional[str] = None,
        type: str = "text",
        width: int = 100,
        min_width: int = 40,
        stretch: bool = False,
        visible: bool = True,
        hideable: bool = True,
        is_key: bool = False,
        format: Optional[str] = None,
        alignment: Optional[str] = None,
        summary: Optional[str] = None,
        filter: bool = True,
        filter_operator: Optional[str] = None,
        badges: Optional[Dict[str, str]] = None,
        items: Optional[List[str]] = None,
        editable: bool = False,
        foreground: Any = None,
        background: Any = None,
        checkable: bool = True,
        empty_text: str = "",
        required: bool = False,
        minimum: Any = None,
        maximum: Any = None,
        max_length: Optional[int] = None,
        validator: Optional[Callable] = None,
        editable_if: Optional[Callable] = None,
        error_message: Optional[str] = None,
        preserve_display: bool = False,
        display_formatter: Optional[Callable] = None,
        sort_key: Optional[Callable] = None,
        value_parser: Optional[Callable] = None,
    ):
        if type not in COLUMN_TYPES:
            raise ValueError(f"Unknown column type {type!r}; use one of {COLUMN_TYPES}")
        if alignment is not None and alignment not in ALIGNMENTS:
            raise ValueError(f"Unknown alignment {alignment!r}; use one of {ALIGNMENTS}")
        if summary is not None and summary not in SUMMARY_OPS:
            raise ValueError(f"Unknown summary {summary!r}; use one of {SUMMARY_OPS}")
        self.key = str(key)
        self.title = title if title is not None else self.key
        self.type = type
        self.width = int(width)
        self.min_width = int(min_width)
        self.stretch = bool(stretch)
        self.visible = bool(visible)
        self.hideable = bool(hideable)
        self.is_key = bool(is_key)
        self.format = format
        self.alignment = alignment
        self.summary = summary
        self.filter = bool(filter)
        if filter_operator is None:
            self.filter_operator = default_operator(type)
        else:
            op = normalize_operator(filter_operator)
            if op not in OPERATOR_CODES:
                raise ValueError(f"Unknown filter operator {filter_operator!r}")
            self.filter_operator = op
        self.badges = dict(badges) if badges else {}
        self.items = list(items) if items else []
        self.editable = bool(editable)
        if max_length is not None and max_length < 0:
            raise ValueError("max_length must be nonnegative")
        if minimum is not None and maximum is not None and minimum > maximum:
            raise ValueError("minimum exceeds maximum")
        self.required = required
        self.minimum = minimum
        self.maximum = maximum
        self.max_length = max_length
        self.validator = validator
        self.editable_if = editable_if
        self.error_message = error_message
        if not isinstance(preserve_display, bool):
            raise TypeError("preserve_display must be boolean")
        for name, fn in (("display_formatter", display_formatter), ("sort_key", sort_key),
                         ("value_parser", value_parser)):
            if fn is not None and not callable(fn):
                raise TypeError(f"{name} must be callable")
        self.preserve_display = preserve_display
        self.display_formatter = display_formatter
        self.sort_key = sort_key
        self.value_parser = value_parser
        self.foreground: Optional[Callable] = foreground
        self.background: Optional[Callable] = background
        self.checkable = bool(checkable)
        # Shown (dimmed by the host if wanted) for empty cells; filters, sorting and
        # summaries still treat the cell as empty. E.g. "Nunca" for a last-login column.
        self.empty_text = str(empty_text or "")

    @property
    def custom_values(self):
        return (self.preserve_display or self.value_parser is not None
                or self.display_formatter is not None or self.sort_key is not None)

    # -- derived properties -------------------------------------------
    @property
    def effective_format(self) -> Optional[str]:
        """The display format, with the per-type default applied."""
        if self.format:
            return self.format
        if self.type == "number":
            return DEFAULT_NUMBER_FORMAT
        if self.type == "date":
            return DEFAULT_DATE_FORMAT
        if self.type == "datetime":
            return DEFAULT_DATETIME_FORMAT
        return None

    @property
    def effective_alignment(self) -> str:
        if self.alignment:
            return self.alignment
        if self.type == "number":
            return "right"
        if self.type == "checkbox":
            return "center"
        return "left"

    def __repr__(self):
        return f"ColumnDef({self.key!r}, type={self.type!r})"
