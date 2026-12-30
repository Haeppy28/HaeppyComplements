import json
from ..powergrid.core.paging_cache import PageCache
from ..powergrid.core.paging_types import PageCacheConfig


class BlockCache(PageCache):
    def __init__(self, config):
        super().__init__(PageCacheConfig(enabled=config.enabled, max_pages=config.max_blocks,
                                         ttl_seconds=config.ttl_seconds or None))

    def put(self,key,result):
        # Skip non-copyable results instead of sharing live Qt objects with the cache.
        try:
            super().put(key,result)
        except (TypeError,ValueError):
            self.data.pop(key,None)

    @staticmethod
    def key(req):
        return (req.search,json.dumps(req.filters,sort_keys=True),req.sort,req.limit,req.offset,req.parent_id)
