"""Theme loading for PowerGrid: ``.qss`` templates with ``@token`` placeholders.

A style file may contain, besides ordinary QSS rules:

``@extends light``
    start from the rules of another style (``light``, ``dark`` or a path);
``@define name value;``
    default value of a token (``@define accent #2563eb;``).

Rules use ``@name`` placeholders that are replaced (longest names first) by
the merged token dictionary: the defaults of the style, then the tokens passed
to ``PowerGrid(tokens=...)`` / ``set_tokens``.  Python code that paints
(header, delegates) reads the same dictionary.
"""

import logging
import os
import re
import tempfile
from typing import Dict, Tuple

log = logging.getLogger("haeppycomplements.powergrid")

STYLE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "styles")
BUILTIN_STYLES = ("light", "dark")

_DEFINE_RE = re.compile(r"^[ \t]*@define[ \t]+([A-Za-z_][A-Za-z0-9_]*)[ \t]+(.+?);[ \t]*$",
                        re.MULTILINE)
_EXTENDS_RE = re.compile(r"^[ \t]*@extends[ \t]+(\S+?);?[ \t]*$", re.MULTILINE)
_TOKEN_RE = re.compile(r"@([A-Za-z_][A-Za-z0-9_]*)")


def style_path(name_or_path: str) -> str:
    """Resolve ``"light"``/``"dark"`` or a file path to a file path."""
    if name_or_path in BUILTIN_STYLES:
        return os.path.normpath(os.path.join(STYLE_DIR, name_or_path + ".qss"))
    return name_or_path


def load_style(name_or_path: str, _seen=None, *, defined=None) -> Tuple[str, Dict[str, str]]:
    """Return ``(rules, default_tokens)`` of a style, resolving ``@extends``."""
    seen = _seen or set()
    path = style_path(name_or_path)
    key = os.path.abspath(path)
    if key in seen:
        raise ValueError(f"Circular @extends in style {name_or_path!r}")
    seen.add(key)
    with open(path, "r", encoding="utf-8") as fh:
        text = fh.read()

    base_rules, tokens = "", {}
    ext = _EXTENDS_RE.search(text)
    if ext:
        base = ext.group(1)
        base_rules, tokens = load_style(base, seen, defined=defined)
    elif name_or_path != "light" and key != os.path.abspath(style_path("light")):
        # A custom file without @extends still gets the light token defaults.
        _rules, tokens = load_style("light", seen | set())
    tokens = dict(tokens)
    for m in _DEFINE_RE.finditer(text):
        tokens[m.group(1)] = m.group(2).strip()
        if defined is not None and name_or_path not in BUILTIN_STYLES:
            defined.add(m.group(1))
    rules = _DEFINE_RE.sub("", _EXTENDS_RE.sub("", text))
    return base_rules + "\n" + rules, tokens


def render(rules: str, tokens: Dict[str, str]) -> str:
    """Replace ``@token`` placeholders (unknown ones are left untouched)."""
    def sub(match):
        name = match.group(1)
        return str(tokens[name]) if name in tokens else match.group(0)
    return _TOKEN_RE.sub(sub, rules)


_CHECK_SVG = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 14 14" width="14" height="14">'
              '<path d="M3.4 7.3l2.4 2.4 4.8-5.2" fill="none" stroke="{color}" stroke-width="1.8" '
              'stroke-linecap="round" stroke-linejoin="round"/></svg>')


def check_mark_path(color: str) -> str:
    """Path of a check-mark SVG in ``color`` for ``image: url(...)`` rules.

    QSS cannot draw a check mark inside a styled indicator, so the image is
    written once per color to a cache folder.  Returns ``""`` if it cannot be
    written (the indicator is then shown filled, without the mark).
    """
    safe = re.sub(r"[^0-9A-Za-z]", "", color or "") or "ffffff"
    folder = os.path.join(tempfile.gettempdir(), "haeppycomplements")
    path = os.path.join(folder, f"check_{safe}.svg")
    try:
        if not os.path.exists(path):
            os.makedirs(folder, exist_ok=True)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(_CHECK_SVG.format(color=color or "#ffffff"))
    except OSError as exc:
        log.warning("Cannot write check mark image: %s", exc)
        return ""
    return path.replace("\\", "/")
