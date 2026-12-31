"""Per-grid resolved colors. No widget or application-global palette state."""
from PySide6.QtGui import QColor

ALIASES = {
    "filter_check_bg": "accent",
    "filter_check_mark": "accent_text",
    "filter_indicator": "accent",
    "filter_indicator_bg": "accent_soft",
    "summary_calculation": "accent",
    "menu_icon": "muted",
}


CONTROL_DEFAULTS = {
    "popup_border": "border",
    "popup_button_border": "border",
    "popup_input_border": "input_border",
    "popup_input_text": "text",
    "popup_text": "text",
    "popup_count": "muted",
    "popup_grip": "muted",
    "popup_find": "menu_icon",
    "header_indicator": "muted",
}


def contrast(color):
    """Choose the more legible of black and white using relative luminance."""
    def linear(v):
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b, _ = QColor(color).getRgbF()
    luminance = 0.2126 * linear(r) + 0.7152 * linear(g) + 0.0722 * linear(b)
    return "#000000" if luminance > 0.179 else "#ffffff"


def blend(accent, surface, weight):
    a, b = QColor(accent), QColor(surface)
    return QColor.fromRgbF(*(x * weight + y * (1 - weight)
                             for x, y in zip(a.getRgbF()[:3], b.getRgbF()[:3]))).name()


def resolve(base, overrides, defined=()):
    """Distinguish explicit application choices from inherited QSS defaults."""
    result = dict(base)
    result.update(overrides)
    explicit = set(defined) | set(overrides)
    accent = result["accent"]
    if "accent" in explicit and QColor(accent).isValid():
        def derive(name, value):
            if name not in explicit:
                result[name] = value
        surface = result["surface"]
        derive("accent_text", contrast(accent))
        derive("accent_soft", blend(accent, surface, 0.13 if QColor(surface).lightness() > 128 else 0.23))
        derive("selection_bg", result["accent_soft"])
        derive("frozen_divider", blend(accent, surface, 0.58))
        derive("paging_action", accent)
        derive("paging_hover", result["accent_soft"])
    for name, source in ALIASES.items():
        if name not in explicit:
            result[name] = result[source]
    for name, source in CONTROL_DEFAULTS.items():
        if name not in explicit and (source in explicit or "surface" in explicit
                                     or (source == "menu_icon" and "muted" in explicit)):
            result[name] = result[source]
    return result


def widget_tokens(widget):
    """Read the nearest palette, including from header editors and detached menus."""
    while widget is not None:
        tokens = getattr(widget, "_tokens", None)
        if tokens:
            return tokens
        widget = widget.parentWidget()
    return {}
