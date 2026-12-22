"""Build the group tree independently of the rows currently expanded in Qt."""
import weakref
from dataclasses import replace

from PySide6.QtGui import QColor, QIcon

from .value_formatter import ordered
from .group_types import GroupConfig, GroupInfo, GroupLevel, GroupStyle
from ..features.group_summaries import group_summaries
from ..features.summaries import allowed_ops


def normalize(config, model, columns):
    if config is None:
        config = GroupConfig()
    if not isinstance(config, GroupConfig):
        raise TypeError("Expected GroupConfig")
    levels = []
    names = set()
    positions = ("header", "footer", "both")
    if type(config.indent) is not int or config.indent < 0 or config.subtotal_position not in positions:
        raise ValueError("Invalid indent or subtotal position")
    for icon in (config.expanded_icon, config.collapsed_icon):
        if icon is not None and not isinstance(icon, QIcon):
            raise TypeError("Group icons must be QIcon instances")
    for item in config.levels:
        level = GroupLevel(item) if isinstance(item, str) else item
        if not isinstance(level, GroupLevel):
            raise TypeError("Expected a column key or GroupLevel")
        if level.column not in columns:
            raise KeyError(level.column)
        if level.column in names or level.order not in ("source", "asc", "desc"):
            raise ValueError(f"Invalid or repeated grouping level: {level.column}")
        if level.subtotal_position is not None and level.subtotal_position not in positions:
            raise ValueError("Invalid subtotal position")
        names.add(level.column)
        levels.append(replace(level, subtotals=None if level.subtotals is None else dict(level.subtotals)))
    for entry in [config, *levels]:
        if entry.style is not None:
            style = entry.style
            if not isinstance(style, GroupStyle):
                raise TypeError("Expected GroupStyle")
            if not all(type(n) is int and n > 0 for n in (style.height, style.font_size)):
                raise ValueError("Invalid group dimensions")
            for color in (style.foreground, style.background, style.icon_color,
                          style.count_color, style.subtotal_color, style.border_color):
                if color is not None and not QColor(color).isValid():
                    raise ValueError(f"Invalid group color {color!r}")
        for key, op in (entry.subtotals or {}).items():
            definition = model.get_column(columns[key])
            if not callable(op) and op not in allowed_ops(definition.type):
                raise ValueError(f"Invalid subtotal {op!r} for {key}")
    return replace(config, levels=tuple(levels), subtotals=dict(config.subtotals))


class GroupEngine:
    def __init__(self, grid):
        self.grid = weakref.proxy(grid)
        self.columns = grid._key_index
        self.config = GroupConfig()
        self.overrides = {}
        self.nodes = {}
        self.children = {}
        self.members = {}
        self.labels = {}
        self.row_paths = {}
        self.titles = {}
        self.counts = {}

    def option(self, depth, name):
        value = getattr(self.config.levels[depth], name)
        return getattr(self.config, name) if value is None else value

    def style(self, depth):
        return self.option(depth, "style") or GroupStyle()

    def set_open(self, path, expanded):
        node = self.nodes[path]
        if expanded == self.option(node.level, "expanded"):
            self.overrides.pop(path, None)
        else:
            self.overrides[path] = expanded
        self.nodes[path] = replace(node, expanded=expanded)

    def info(self, path):
        node = self.nodes[path]
        return replace(node, subtotals=dict(node.subtotals))

    def build(self):
        self.full_members = {}
        manager = self.grid._paging
        if (manager and manager.config.mode != "none" and not manager.external
                and manager.config.summary_scope == "filtered"):
            for row in manager.all_rows:
                path = ()
                for level in self.config.levels:
                    col = self.columns[level.column]
                    value = self.grid.model.get_raw_value(row, col)
                    try:
                        hash(value)
                    except TypeError:
                        value = self.grid.model.cache(col).display[row]
                    path += (value,)
                    self.full_members.setdefault(path, []).append(row)
        self.nodes.clear()
        self.children.clear()
        self.members.clear()
        self.labels.clear()
        self.row_paths.clear()
        self.titles.clear()
        self.counts.clear()
        if self.config.levels:
            # Keep sibling order consistent across parents and filter changes.
            self.order = {}
            for level in self.config.levels:
                if level.order == "source":
                    col = self.columns[level.column]
                    rank = self.order[col] = {}
                    for i in range(self.grid.model.rowCount()):
                        rank.setdefault(self.grid.model.cache(col).display[i], i)
            self._branch((), self.grid.proxy.source_rows())

    def _branch(self, parent, rows):
        depth = len(parent)
        level = self.config.levels[depth]
        model = self.grid.model
        col = self.columns[level.column]
        buckets = {}
        for row in rows:
            value = model.get_raw_value(row, col)
            try:
                hash(value)
            except TypeError:
                value = model.cache(col).display[row]
            buckets.setdefault(value, []).append(row)
        if level.order == "source":
            display = model.cache(col).display
            keys = sorted(buckets, key=lambda k: self.order[col][display[buckets[k][0]]])
        else:
            cache = model.cache(col).sort
            def sort_key(k):
                return cache[buckets[k][0]]
            keys = ordered([k for k in buckets if sort_key(k) is not None], sort_key,
                           level.order == "desc", level.column, model.formattingError.emit)
            keys.extend(k for k in buckets if sort_key(k) is None)
        self.children[parent] = []
        for value in keys:
            path = parent + (value,)
            self.children[parent].append(path)
            members = self.members[path] = buckets[value]
            children = depth + 1 < len(self.config.levels)
            operations = self.option(depth, "subtotals")
            manager = self.grid._paging
            if manager and manager.external and manager.config.summary_scope == "filtered":
                from ..features.group_summaries import supplied_subtotals
                values, self.labels[path] = supplied_subtotals(self.grid, path, operations)
            else:
                values, self.labels[path] = group_summaries(
                    model, self.columns, operations, self.full_members.get(path, members),
                    path, self.grid.groupCalculationError.emit)
            expanded = self.overrides.get(path, self.option(depth, "expanded"))
            node = GroupInfo(path, depth, level.column, value, len(members), expanded,
                             values, parent, children)
            self.nodes[path] = node
            title = model.cache(col).display[members[0]] or level.empty_text
            if level.title:
                title = f"{level.title}: {title}"
            count = "1 registro" if node.count == 1 else f"{node.count} registros"
            try:
                if level.label_formatter:
                    title = str(level.label_formatter(self.info(path)))
                if self.config.count_formatter:
                    count = str(self.config.count_formatter(node.count))
            except Exception as exc:
                self.grid.groupCalculationError.emit(path, level.column, str(exc))
            if manager and manager.config.mode != "none":
                count += " en página" if not manager.lazy else " cargados"
            self.titles[path], self.counts[path] = title, count
            if children:
                self._branch(path, members)
            else:
                for row in members:
                    self.row_paths[row] = path

    def flatten(self, parent=()):
        for path in self.children.get(parent, ()):
            node = self.nodes[path]
            yield "header", path
            if not node.expanded:
                continue
            if node.has_children:
                yield from self.flatten(path)
            else:
                for row in self.members[path]:
                    yield "data", row
            if (self.option(node.level, "show_subtotals") and self.labels[path]
                    and self.option(node.level, "subtotal_position") in ("footer", "both")):
                yield "footer", path
