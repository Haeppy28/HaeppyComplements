"""Validate the column tree once. Geometry depends only on visible columns."""
from collections.abc import Mapping
from copy import deepcopy
from dataclasses import fields, replace

from PySide6.QtGui import QColor

from .header_types import HeaderConfig, HeaderGroup, HeaderStyle


def _sequence(value, name):
    if not isinstance(value, (tuple, list)):
        raise ValueError(f"{name} must be a list or tuple")
    return value


def _positive(n):
    return type(n) is int and n > 0


def _style(style):
    if not isinstance(style, HeaderStyle):
        raise ValueError("Expected HeaderStyle")
    for color in (style.background, style.foreground, style.bottom_border):
        if color is not None and (not isinstance(color, str) or not QColor(color).isValid()):
            raise ValueError("Invalid header color")
    if style.alignment not in (None, "left", "center", "right"):
        raise ValueError("Invalid header alignment")
    if style.font_size is not None and not _positive(style.font_size):
        raise ValueError("Invalid header font size")
    if style.font_family is not None and not isinstance(style.font_family, str):
        raise ValueError("Invalid font family")
    if any(v is not None and type(v) is not bool for v in (style.bold, style.italic)):
        raise ValueError("Invalid font flag")


class HeaderEngine:
    def __init__(self, config, keys):
        if not isinstance(config, HeaderConfig) or type(config.visible) is not bool:
            raise ValueError("Expected HeaderConfig with boolean visibility")
        config = deepcopy(config)
        self.groups = {}
        self.paths = {}
        self.styles = {}
        self.colors = {}
        self.depth = 0
        counts = {}
        for group in _sequence(config.groups, "groups"):
            self._visit(group, (), keys, counts)
        if not self.groups:
            raise ValueError("At least one header group is required")
        levels = self.depth + 1 if config.levels is None else config.levels
        if not _positive(levels) or levels > self.depth + 1:
            raise ValueError("Invalid number of header levels")
        for mapping in (config.heights, config.styles):
            if not isinstance(mapping, Mapping) or any(
                    not _positive(k) or k > self.depth for k in mapping):
                raise ValueError("Unknown header level")
        if not all(_positive(h) for h in config.heights.values()):
            raise ValueError("Header heights must be positive integers")
        for style in config.styles.values():
            _style(style)
        self.config = replace(config, levels=levels)
        for key, (level, _) in self.colors.items():
            base = config.styles.get(level, HeaderStyle())
            custom = self.groups[key].style
            if custom:
                base = replace(base, **{f.name: getattr(custom, f.name)
                                        for f in fields(custom) if getattr(custom, f.name) is not None})
            self.styles[key] = base

    def _visit(self, group, parent, keys, counts):
        if not isinstance(group, HeaderGroup):
            raise ValueError("Expected HeaderGroup")
        key = group.key
        if not isinstance(key, str) or not key.strip() or key in self.groups:
            raise ValueError(f"Invalid or duplicate group key: {key!r}")
        if not isinstance(group.title, str) or not group.title.strip() or not isinstance(group.tooltip, str):
            raise ValueError("Invalid group title or tooltip")
        if not group.columns and not group.children:
            raise ValueError(f"Empty group: {key}")
        if group.style is not None:
            _style(group.style)
        self.groups[key] = group
        path = parent + (key,)
        level = len(path)
        self.depth = max(level, self.depth)
        self.colors[key] = (level, counts.get(level, 0) % 2)
        counts[level] = counts.get(level, 0) + 1
        for column in _sequence(group.columns, "columns"):
            if not isinstance(column, str) or column not in keys or column in self.paths:
                raise ValueError(f"Unknown or repeated header column: {column!r}")
            self.paths[column] = path
        for child in _sequence(group.children, "children"):
            self._visit(child, path, keys, counts)

    def changed_group(self, key, **changes):
        updated = replace(self.groups[key], **changes)

        def visit(group):
            if group.key == key:
                return updated
            return replace(group, children=tuple(map(visit, group.children)))

        return replace(self.config, groups=tuple(map(visit, self.config.groups)))

    def bands(self):
        if self.config.visible:
            for level in range(self.depth + 2 - self.config.levels, self.depth + 1):
                yield level, self.config.heights.get(level, 29)

    def spans(self, columns, level):
        """Merge consecutive fragments only within a single scrolling zone."""
        runs = []
        for column, pinned, left, right in columns:
            path = self.paths.get(column, ())
            if len(path) < level or right <= left:
                continue
            key = path[level - 1]
            if runs and runs[-1][:2] == (key, pinned) and runs[-1][3] == left:
                left = runs.pop()[2]
            runs.append((key, pinned, left, right))
        return runs
