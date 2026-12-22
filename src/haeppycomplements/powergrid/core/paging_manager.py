"""One active data request per grid. The application owns all external I/O."""
import weakref
from dataclasses import replace

from PySide6.QtCore import QObject, QTimer

from .paging_cache import PageCache
from .paging_edits import PagingEdits
from .paging_query import criteria, request
from .paging_types import PageCacheConfig, PageError, PageInfo, PageResult


class PagingManager(QObject):
    def __init__(self, grid):
        super().__init__(grid)
        self.grid = weakref.proxy(grid)
        self.config = grid._paging_config
        self.cache = PageCache(self.config.cache or PageCacheConfig())
        self.edits = PagingEdits()
        self.base_tracking = grid.model.tracker.enabled
        self.serial = 0
        self.pending = self.failed = self.error = self.value_request = None
        self.page = 1
        self.total = None
        self.more = self.applying = self.started = self.navigating = False
        self.query = criteria(grid)
        self.all_rows = []
        self.summaries = {}
        self.groups = {}
        self.fill = QTimer(self)
        self.fill.setSingleShot(True)
        self.fill.timeout.connect(self.check_scroll)
        bar = grid.table_view.verticalScrollBar()
        bar.valueChanged.connect(self.schedule_fill)
        bar.rangeChanged.connect(self.schedule_fill)
        grid.filtersChanged.connect(self.query_changed)
        grid.stateChanged.connect(self.query_changed)
        grid.changesAccepted.connect(self.accepted)
        grid.rowModified.connect(self.modified)

    @property
    def external(self):
        return self.config.mode != "none" and self.config.source == "external"

    @property
    def lazy(self):
        return self.config.mode in ("load_more", "infinite")

    @property
    def maximum(self):
        n = self.config.page_size
        return None if self.total is None else (self.total + n - 1) // n

    def info(self):
        return PageInfo(self.page, self.config.page_size, self.total, self.maximum,
                        self.grid.visible_row_count(), self.more, self.pending is not None,
                        self.config.mode, self.error)

    def render(self):
        grid = self.grid
        grid._paging_bar.render(self.info(), self.config)
        if not self.external or self.pending or grid._paging_empty.geometry().isEmpty():
            grid._paging_empty.setGeometry(grid.table_view.viewport().rect())
        grid._paging_empty.setVisible(self.config.mode != "none" and self.total == 0 and
                                      not self.pending and not self.error)

    def configure(self, cfg, *, restore=False):
        g = self.grid
        old = self.config
        external = cfg.mode != "none" and cfg.source == "external"
        model = g.model
        editable = g._editable or any(model.get_column(i).checkable for i in model.checkbox_cols)
        if external and (editable or model.tracker.enabled):
            if model._key_col is None:
                raise ValueError("External edits need a unique is_key column")
        provider_changed = external != self.external or cfg.context != old.context
        if provider_changed and (self.external or external) and g.has_changes():
            raise ValueError("Resolve pending edits before switching providers")
        reset = (restore or provider_changed or cfg.mode != old.mode
                 or cfg.page_size != old.page_size or not self.started)
        if reset:
            self.cancel()
            self.value_request = None
            self.error = self.failed = None
            self.page = 1
            self.total = None
            self.more = False
            self.summaries, self.groups = {}, {}
        self.config = g._paging_config = cfg
        if old.cache != cfg.cache:
            self.cache = PageCache(cfg.cache or PageCacheConfig())
        if (provider_changed or old.mode != cfg.mode or
                (old.page_size != cfg.page_size and self.cache.config.invalidate_on_page_size)):
            self.invalidate()
        self.query = criteria(g)
        g.proxy.paging = self if cfg.mode != "none" else None
        if external and editable:
            model.tracker.enabled = True
        if not external and provider_changed:
            model.tracker.enabled = self.base_tracking
            model.page_edits = None
        if provider_changed:
            self.edits.rows.clear()
            model.clear_errors()
            g._external_values.clear()
        if cfg.mode == "none" or external:
            self.all_rows = []
        self.started = True
        if cfg.mode == "none":
            g.proxy.refresh()
        elif reset and external:
            model.receive_page([], self.edits, False)
            if restore or old.mode != "none":
                self.go(1, "view" if restore else "config")
            elif cfg.auto_load:
                QTimer.singleShot(0, self.initial_load)
        elif reset:
            self.go(1, "config")
        else:
            g._update_summaries()
            if g.is_grouped():
                g.refresh_groups()
        self.render()
        if old.mode != cfg.mode:
            g.pagingModeChanged.emit(cfg.mode)
        if old.page_size != cfg.page_size:
            g.pageSizeChanged.emit(cfg.page_size)

    def initial_load(self):
        if self.external and not self.pending and self.total is None and not self.error and not self.grid.row_count():
            self.go(1, "initial")

    def local_slice(self, ordered):
        self.all_rows = ordered
        self.total = len(ordered)
        self.page = min(self.page, self.maximum or 1)
        end = self.page * self.config.page_size
        self.more = end < self.total
        return ordered[0 if self.lazy else end - self.config.page_size:end]

    def query_changed(self, *_):
        if self.applying or self.config.mode == "none" or self.grid._state_silent:
            return
        new = criteria(self.grid)
        old = self.query
        if new == old:
            return
        self.query = new
        self.value_request = None
        self.grid._external_values.clear()
        reason = "filter" if new[0] != old[0] else "sort" if new[1] != old[1] else "layout"
        cache = self.cache.config
        if ((new[0] != old[0] and cache.invalidate_on_filter)
                or (new[1] != old[1] and cache.invalidate_on_sort) or new[2:] != old[2:]):
            self.invalidate()
        if self.external:
            self.cancel()
            self.summaries, self.groups = {}, {}
            self.total, self.more = None, False
            self.grid.model.receive_page([], self.edits, False)
        self.go(1, reason)

    def next_id(self):
        self.serial += 1
        return self.serial

    def value_query(self, column):
        self.value_request = request(self.query, self.config, self.next_id(), 1, "values", column)
        self.grid.filterValuesRequested.emit(self.value_request)

    def key(self, page):
        return (self.config.context, self.config.mode, self.config.page_size, self.query, page)

    def invalidate(self, page=None):
        self.cache.invalidate(page)
        if self.cache.config.enabled:
            self.grid.cacheChanged.emit(self.cache.info())

    def go(self, page, reason="navigate", force=False):
        if self.config.mode == "none" or type(page) is not int or page < 1:
            return False
        if reason == "navigate":
            if self.lazy and page != self.page + 1 and not (page == 1 and not self.grid.row_count()):
                return False
            if self.maximum is not None and page > max(1, self.maximum):
                return False
            if self.maximum is None and page > self.page and (not self.more or page > self.page + 1):
                return False
        if not self.external:
            before = self.page
            self.page = page
            self.navigating = reason == "navigate"
            try:
                self.grid.proxy.refresh()
            finally:
                self.navigating = False
            self.completed(before, self.lazy and page > 1)
            return True
        if self.lazy and reason == "navigate" and page == 1 and not self.grid.row_count():
            reason = "initial"
        if self.pending and self.pending.page == page and not force:
            return False
        self.cancel()
        self.error = self.failed = None
        req = request(self.query, self.config, self.next_id(), page, reason)
        self.pending = req
        self.render()
        self.grid.loadingChanged.emit(True)
        if self.pending is not req:
            return False
        cached = None if force else self.cache.get(self.key(page))
        if cached is not None:
            return self.result(replace(cached, request_id=req.request_id), cached=True)
        self.grid.pageRequested.emit(req)
        return True

    def completed(self, before, append):
        if not append:
            self.grid.table_view.verticalScrollBar().setValue(0)
        if self.grid.frozen_count():
            self.grid._frozen_view.restore_page_scroll(self.grid.table_view.verticalScrollBar().value())
        self.render()
        info = self.info()
        if before != self.page:
            self.grid.pageChanged.emit(self.page)
        self.grid.pageLoaded.emit(info)
        if not info.has_more:
            self.grid.endReached.emit()
        else:
            self.schedule_fill()

    def result(self, result, cached=False):
        req = self.pending
        if (not req or not isinstance(result, PageResult) or type(result.request_id) is not int
                or req.request_id != result.request_id):
            return False
        total = result.total_rows
        append = self.lazy and req.page > 1
        before = self.page
        previous = (self.page, self.total, self.more, self.summaries, self.groups)
        try:
            n = len(result.rows)
            if n > req.limit or (total is not None and (type(total) is not int or total < 0)):
                raise ValueError("Invalid page length or total")
            if result.has_more is not None and type(result.has_more) is not bool:
                raise ValueError("has_more must be boolean")
            if total is None and result.has_more is None:
                raise ValueError("Provide total_rows or has_more")
            more = req.offset + n < total if total is not None else result.has_more
            if total is not None and result.has_more is not None and result.has_more != more:
                raise ValueError("total_rows conflicts with has_more")
            if (more and n < req.limit) or (total is not None and n and req.offset + n > total):
                raise ValueError("Inconsistent page boundaries")
            if total is not None and req.offset >= total and req.page > 1:
                self.cancel()
                return self.go(1, "restart", True)
            if append and req.offset != self.grid.row_count():
                raise ValueError("Non-contiguous block")
            self.applying = True
            self.page, self.total, self.more = req.page, total, more
            self.summaries = dict(result.summaries)
            self.groups = {**(self.groups if append else {}), **result.group_summaries}
            bar = self.grid.table_view.verticalScrollBar()
            position = bar.value()
            self.grid.model.receive_page(result.rows, self.edits, append)
            if append:
                bar.setValue(position)
        except (ValueError, TypeError, AttributeError, KeyError) as exc:
            self.page, self.total, self.more, self.summaries, self.groups = previous
            self.fail(PageError(req.request_id, str(exc)))
            return False
        finally:
            self.applying = False
        self.pending = None
        if not cached:
            self.cache.put(self.key(req.page), result)
        if self.cache.config.enabled:
            self.grid.cacheChanged.emit(self.cache.info())
        self.grid.loadingChanged.emit(False)
        self.completed(before, append)
        return True

    def fail(self, error):
        if (not self.pending or not isinstance(error, PageError) or type(error.request_id) is not int
                or self.pending.request_id != error.request_id):
            return False
        self.failed, self.pending, self.error = self.pending, None, error
        self.render()
        self.grid.loadingChanged.emit(False)
        self.grid.pageLoadFailed.emit(error)
        return True

    def retry(self):
        return bool(self.failed and self.go(self.failed.page, "retry", True))

    def cancel(self):
        if not self.pending:
            return False
        req, self.pending = self.pending, None
        self.render()
        self.grid.loadingChanged.emit(False)
        self.grid.requestCancelled.emit(req.request_id)
        return True

    def schedule_fill(self, *_):
        if self.config.mode == "infinite":
            self.fill.start(20)

    def check_scroll(self):
        bar = self.grid.table_view.verticalScrollBar()
        if (self.config.mode == "infinite" and self.grid.isVisible() and self.more
                and not self.pending and not self.error
                and (bar.maximum() == 0 or (bar.value() > 0 and
                     bar.maximum() - bar.value() <= self.config.load_threshold))):
            self.go(self.page + 1)

    def modified(self, key, dirty):
        if not dirty:
            self.edits.rows.pop(key, None)

    def accepted(self, *_):
        if self.external:
            self.invalidate()
