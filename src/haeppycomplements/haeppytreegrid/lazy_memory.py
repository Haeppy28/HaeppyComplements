from sys import getsizeof
from ..haeppytree.nodes import descendants


def estimate(obj,seen):
    if id(obj) in seen:
        return 0
    seen.add(id(obj))
    total = getsizeof(obj)
    if isinstance(obj,dict):
        total += sum(estimate(k,seen)+estimate(v,seen) for k,v in obj.items())
    elif isinstance(obj,(list,tuple,set)):
        total += sum(estimate(v,seen) for v in obj)
    elif hasattr(obj,"__dict__") and not isinstance(obj,type):
        total += estimate(vars(obj),seen)
    return total


class Memory:
    def memory_info(self):
        return dict(nodes=len(self.model.nodes),loaded=self.loaded_count(),
                    estimated_bytes=estimate((self.model.roots,self._lazy.cache.data),set()))

    def _over_limit(self):
        mem = self._lazy.cfg.memory
        return bool((mem.max_loaded_nodes and self.loaded_count()>mem.max_loaded_nodes)
                    or (mem.max_memory_mb and self.memory_info()["estimated_bytes"]>mem.max_memory_mb*1048576))

    def release_unused(self):
        manager = self._lazy
        mem = manager.cfg.memory
        selected = self.get_selected_node()
        path = self.get_path(selected.id) if selected else []
        candidates = []
        for key,b in list(manager.branches.items()):
            n = self.get_node(key)
            if not n or not n.children or not b.managed or manager.in_use(n):
                continue
            if (mem.protect_expanded and any(x.expanded for x in descendants(n))) or (mem.protect_selected and n in path):
                continue
            candidates.append((int(mem.release_collapsed_first and n.expanded),b.touched,key))
        before = self.loaded_count()
        limited = mem.max_loaded_nodes or mem.max_memory_mb
        for _,_,key in sorted(candidates):
            while self.get_node(key) and self.get_node(key).children:
                if limited and not self._over_limit():
                    return before-self.loaded_count()
                if not manager.release(key,tail=True):
                    break
        if mem.max_memory_mb:
            while manager.cache.data and self._over_limit():
                manager.cache.data.popitem(last=False)
                self.cacheChanged.emit()
        if self._over_limit():
            self.memoryLimitReached.emit(self.memory_info())
        return before-self.loaded_count()
