"""Sparse edit journal. Store only the first value of each pending cell."""


class ChangeTracker:
    def __init__(self, enabled):
        self.enabled = enabled
        self.originals = {}
        self.count = 0

    def pending_columns(self, key):
        return tuple(self.originals.get(key, ()))

    def record(self, key, column, old, new):
        if not self.enabled or old == new:
            return
        row = self.originals.setdefault(key, {})
        if column not in row:
            row[column] = old
            self.count += 1
        elif row[column] == new:
            del row[column]
            self.count -= 1
            if not row:
                del self.originals[key]

    def forget(self, key):
        self.count -= len(self.originals.pop(key, {}))
