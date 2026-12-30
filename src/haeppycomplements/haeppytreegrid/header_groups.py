from copy import deepcopy
from dataclasses import replace
from ..powergrid.core.header_engine import HeaderEngine
from ..powergrid.ui.header_bands import HeaderBands


class HeaderGroups:
    _header_engine = None
    _header_bands = None

    def set_header_config(self, config):
        engine = HeaderEngine(config, self._index) if config is not None else None
        if (engine.config if engine else None) == self.get_header_config():
            return
        old_levels = self.header_levels()
        if self._header_bands is None:
            self._header_bands = HeaderBands(self)
            self.layout().insertWidget(1, self._header_bands)
        self._header_engine = engine
        self._header_bands.configure(engine)
        self.headerConfigChanged.emit(self.get_header_config())
        if old_levels != self.header_levels():
            self.headerLevelsChanged.emit(self.header_levels())
        self._state_changed()

    def get_header_config(self):
        return deepcopy(self._header_engine.config) if self._header_engine else None

    def clear_header_config(self):
        self.set_header_config(None)

    def _require_headers(self):
        if self._header_engine is None:
            raise ValueError("No header groups configured")
        return self._header_engine

    def set_header_levels(self, count):
        config = self._require_headers().config
        if type(count) is not int:
            raise ValueError("Expected an integer level count")
        self.set_header_config(replace(config, levels=count, visible=True))

    def header_levels(self):
        if self._header_engine and self._header_engine.config.visible:
            return self._header_engine.config.levels
        return 1

    def set_header_groups_visible(self, visible):
        self.set_header_config(replace(self._require_headers().config, visible=visible))

    def header_groups_visible(self):
        return self.header_levels() > 1

    def get_header_group(self, key):
        return deepcopy(self._require_headers().groups[key])

    def header_path(self, column):
        self.column_def(column)
        return self._header_engine.paths.get(column, ()) if self._header_engine else ()

    def set_header_style(self, key, style):
        self.set_header_config(self._require_headers().changed_group(key, style=style))

    def set_header_title(self, key, title):
        self.set_header_config(self._require_headers().changed_group(key, title=title))

    def set_header_level_height(self, level, height):
        config = self._require_headers().config
        if type(level) is not int:
            raise ValueError("Expected an integer header level")
        self.set_header_config(replace(config, heights={**config.heights, level: height}))
