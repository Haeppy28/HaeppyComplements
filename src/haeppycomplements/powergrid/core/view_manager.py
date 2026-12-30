"""Per-grid collection of named views. Persistence belongs to the caller."""
import weakref
from copy import deepcopy

from . import view_state
from .view_serializer import checked_view, valid_id


class ViewManager:
    def __init__(self, grid):
        self.grid = weakref.proxy(grid)
        self.items = {}
        self.active = None
        self.initial = grid.save_state(include_filters=True)
        self.base = self.initial
        self.dirty = False
        self.loading = False
        grid.filtersChanged.connect(self.check_changes)
        grid.stateChanged.connect(self.check_changes)

    def _signature(self, state):
        # Window resizes affect stretch widths without changing user preferences.
        columns = [(c["key"], c["visible"],
                    None if self.grid.column_def(c["key"]).stretch else c["width"])
                   for c in state["columns"]]
        return dict(state, columns=columns)

    def check_changes(self, *_):
        if self.loading:
            return
        current = self.grid.save_state(include_filters=True)
        changed = self._signature(current) != self._signature(self.base)
        if self.dirty != changed:
            self.dirty = changed
            self.grid.viewDirtyChanged.emit(changed)

    def _unique(self, name, exclude=None):
        if not isinstance(name, str) or not name.strip():
            raise ValueError("A view needs a non-empty name")
        name = name.strip()
        if any(v["name"].casefold() == name.casefold() for k, v in self.items.items()
               if k != exclude):
            raise ValueError(f"Duplicate view name: {name}")
        return name

    def create(self, name, default):
        return checked_view(dict(id=None, name=self._unique(name), default=default,
                                 state=self.grid.save_state(include_filters=True)))

    def default_id(self):
        return next((k for k, v in self.items.items() if v["default"]), None)

    def load(self, views):
        items, names = {}, set()
        for raw in views:
            view = checked_view(raw, stored=True)
            name = view["name"].casefold()
            if name in names or view["id"] in items:
                raise ValueError("Duplicate view name or id")
            items[view["id"]] = view
            names.add(name)
        if sum(v["default"] for v in items.values()) > 1:
            raise ValueError("Only one default view is allowed")
        previous = self.default_id()
        old = self.items.get(self.active)
        self.items = items
        if old and (self.active not in items or items[self.active]["state"] != old["state"]):
            self.active = None
            self.base = self.initial
            self.check_changes()
        self.grid.viewsChanged.emit()
        if previous != self.default_id():
            self.grid.defaultViewChanged.emit(self.default_id())

    def get(self, key):
        if not valid_id(key) or key not in self.items:
            raise KeyError(f"Unknown view: {key}")
        return deepcopy(self.items[key])

    def update(self, key):
        view = self.get(key)
        view["state"] = self.grid.save_state(include_filters=True)
        self.items[key] = view
        if key == self.active:
            self.base = view["state"]
            self.check_changes()
        self.grid.viewUpdated.emit(deepcopy(view))
        self.grid.viewsChanged.emit()
        return deepcopy(view)

    def rename(self, key, name):
        view = self.get(key)
        view["name"] = self._unique(name, key)
        self.items[key] = view
        self.grid.viewRenamed.emit(key, view["name"])
        self.grid.viewsChanged.emit()
        return deepcopy(view)

    def remove(self, key):
        view = self.get(key)
        del self.items[key]
        if self.active == key:
            self.reset()
        if view["default"]:
            self.grid.defaultViewChanged.emit(None)
        self.grid.viewRemoved.emit(key)
        self.grid.viewsChanged.emit()

    def set_default(self, key):
        self.get(key)
        if key != self.default_id():
            for k, view in self.items.items():
                view["default"] = k == key
            self.grid.defaultViewChanged.emit(key)
            self.grid.viewsChanged.emit()

    def _adapt(self, saved):
        # Resolve missing columns against the original layout, not the previous view.
        state = deepcopy(self.initial)
        for field in ("filters_visible", "summary_visible", "sort"):
            if field in saved:
                state[field] = saved[field]
        known = {c["key"]: c for c in state["columns"]}
        if state["sort"] and state["sort"]["key"] not in known:
            state["sort"] = None
        existing = {c["key"]: c for c in saved["columns"] if c["key"] in known}
        order = view_state._merged_order(self.grid, saved["columns"])
        state["columns"] = [existing.get(k, known[k]) for k in order]
        state["summary"] = {k: v for k, v in state["summary"].items() if k not in existing}
        state["summary"].update(saved.get("summary", {}))
        state.pop("summary_calculations", None)
        if saved.get("summary_calculations"):
            state["summary_calculations"] = saved["summary_calculations"]
        state["version"] = max(3, saved["version"])
        state.pop("frozen_count", None)
        if saved["version"] >= 5 and "frozen_count" in saved:
            count = min(saved["frozen_count"], max(0, len(order) - 1))
            if count:
                state["frozen_count"] = count
            else:
                state["version"] = 4 if "grouping" in saved else 3
        state.pop("grouping", None)
        if saved["version"] >= 4 and "grouping" in saved:
            state["grouping"] = saved["grouping"]
        if saved["version"] >= 6 and "headers" in saved:
            state["headers"] = saved["headers"]
        if "headers" in state:
            state["version"] = 6
        if saved["version"] == 7:
            state["paging"] = saved["paging"]
        if "paging" in state:
            state["version"] = 7
        if saved["version"] >= 3:
            state["filters"] = saved["filters"]
        return state

    def apply(self, key):
        state = self._adapt(self.get(key)["state"])
        self._activate(key, state)
        self.grid.viewApplied.emit(key)

    def reset(self):
        self._activate(None, self.initial)
        self.grid.viewReset.emit()

    def _activate(self, key, state):
        self.loading = True
        try:
            self.grid._width_timer.stop()
            view_state._restore(self.grid, state, notify=False)
            self.active = key
            self.base = self.grid.save_state(include_filters=True)
        finally:
            self.loading = False
        self.check_changes()
        self.grid.filtersChanged.emit()
