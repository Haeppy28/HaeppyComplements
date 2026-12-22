"""Only dirty external rows need to survive replacement of a page."""
from copy import deepcopy


def write_value(obj, name, col, value):
    if isinstance(obj, dict):
        obj[name] = value
    elif isinstance(obj, (tuple, list)):
        if isinstance(obj, tuple):
            obj = list(obj)
        obj.extend([None] * max(0, col + 1 - len(obj)))
        obj[col] = value
    else:
        setattr(obj, name, value)
    return obj


class PagingEdits:
    def __init__(self):
        self.rows = {}

    def remember(self, model):
        for key in model.tracker.originals:
            pos = model.find_row_by_key(key)
            if pos >= 0:
                self.rows[key] = model.row_object(pos)

    def prepare(self, model, records, append):
        data = deepcopy(list(records))
        if not model.tracker.enabled:
            return data
        self.remember(model)
        seen = set()
        for index, obj in enumerate(data):
            key = model._extract(obj)[model._key_col]
            if key is None or key in seen or (append and key in model._positions):
                raise ValueError("External edits require unique, non-null keys")
            seen.add(key)
            for name in model.tracker.pending_columns(key):
                col = model._keys.index(name)
                obj = write_value(obj, name, col, model._extract(self.rows[key])[col])
            data[index] = obj
        return data

    def revert(self, model, key, name, original):
        col = model._keys.index(name)
        row = self.rows[key]
        old = model._extract(row)[col]
        self.rows[key] = write_value(row, name, col, original)
        model.tracker.record(key, name, old, original)
        if key not in model.tracker.originals:
            model.rowModified.emit(key, False)
        model._notify_counts()
        model.cellChanged.emit(key, name, old, original)
