"""Per-provider LRU. Copies isolate cell edits from cached provider rows."""
from collections import OrderedDict
from copy import deepcopy
from time import monotonic


class PageCache:
    def __init__(self, config):
        self.config = config
        self.data = OrderedDict()
        self.hits = self.misses = 0

    def expire(self):
        ttl = self.config.ttl_seconds
        if ttl:
            now = monotonic()
            for key, (t, _) in list(self.data.items()):
                if now - t >= ttl:
                    del self.data[key]

    def get(self, key):
        if not self.config.enabled:
            return None
        self.expire()
        if key not in self.data:
            self.misses += 1
            return None
        self.hits += 1
        self.data.move_to_end(key)
        return deepcopy(self.data[key][1])

    def put(self, key, result):
        if self.config.enabled:
            self.expire()
            self.data[key] = (monotonic(), deepcopy(result))
            self.data.move_to_end(key)
            while len(self.data) > self.config.max_pages:
                self.data.popitem(last=False)

    def invalidate(self, page=None):
        for key in list(self.data):
            if page is None or key[-1] == page:
                del self.data[key]

    def info(self):
        self.expire()
        return dict(enabled=self.config.enabled, pages=len(self.data), hits=self.hits,
                    misses=self.misses, capacity=self.config.max_pages)
