from collections import deque
from threading import Event
from time import monotonic_ns
from PySide6.QtCore import QObject, QTimer, QThreadPool, Signal, Slot, Qt
from .lazy_types import TreeLazyConfig, TreeBranchInfo, TreeLoadState as State
from .lazy_branch import Branch
from .lazy_worker import Worker, Delivery
from .lazy_provider import validate_page
from .lazy_cache import BlockCache
from .lazy_query import query, request
from .lazy_search import remote_targets
from .lazy_protection import protected
from .lazy_memory import Memory
from .lazy_totals import ProviderTotals
from .lazy_restore import Restore


class Manager(QObject):
    reply = Signal(str,object,object)

    def __init__(self, grid, config, provider):
        super().__init__(grid)
        self.grid = grid
        if not isinstance(config,TreeLazyConfig):
            raise TypeError("TreeLazyConfig")
        if provider is not None and not callable(provider):
            raise TypeError("Proveedor inválido")
        self.cfg = config
        self.provider = provider
        self.cache = BlockCache(config.cache)
        self.branches = {}
        self.choices = {}
        self.active = {}
        self.exports = {}
        self.queue = deque()
        self.generation = 0
        self.applying = False
        self.restore = None
        self.delivery = Delivery()
        self.delivery.ready.connect(self.accept,Qt.QueuedConnection)
        self.reply.connect(self.accept)
        self.pool = QThreadPool(self)
        self.pumping = False
        self.pool.setMaxThreadCount(config.max_concurrent_requests)
        self.params = query(grid,config)
        grid.destroyed.connect(self.shutdown)
        self.delay = QTimer(self)
        self.delay.setSingleShot(True)
        self.delay.timeout.connect(self.reload_query)
        grid.nodeExpanded.connect(self.expand)
        grid.nodeCollapsed.connect(self.collapse)
        grid.selectionChanged.connect(self.touch)
        for signal in (grid.sortChanged,grid.searchChanged,grid.filtersChanged):
            signal.connect(self.changed)

    def shutdown(self):
        for _,_,stop in self.active.values():
            stop.set()
        self.active.clear()
        self.queue.clear()
        # Qt can dispose the thread pool first at interpreter shutdown.
        # Queued workers check their cancellation event before invoking the provider.

    def children(self,key):
        return self.grid.model.roots if key is None else self.grid.model.nodes[key].children

    def branch(self,key):
        if key not in self.branches:
            count = len(self.children(key))
            b = self.branches[key] = Branch()
            if count:
                b.state,b.total,b.more = State.LOADED,count,False
        return self.branches[key]

    def state(self,key,value):
        self.branch(key).state = value
        self.grid.branchStateChanged.emit(key,value)
        self.grid.refresh_rules()

    def touch(self,node):
        if node and self.cfg.enabled:
            for n in self.grid.get_path(node.id):
                if n.id in self.branches:
                    self.branches[n.id].touched = monotonic_ns()

    def expand(self,node):
        if self.cfg.enabled and not self.applying and not self.grid._restoring and self.cfg.load_on_expand:
            self.touch(node)
            if not node.children and self.branch(node.id).state in (State.UNLOADED,State.CANCELLED):
                self.start(node.id)

    def collapse(self,node):
        if not self.cfg.enabled or self.applying or self.grid._restoring:
            return
        if self.cfg.cancel_on_collapse:
            self.cancel(node.id)
        if self.cfg.release_on_collapse:
            QTimer.singleShot(0,self,lambda:self.release(node.id) if not node.expanded else None)

    def changed(self,*_):
        if not self.cfg.enabled:
            return
        new = query(self.grid,self.cfg)
        if self.params == new:
            return
        cfg = self.cfg.cache
        if any(flag and a!=b for a,b,flag in zip(self.params,new,
                (cfg.invalidate_on_search,cfg.invalidate_on_filter,cfg.invalidate_on_sort))):
            self.grid.clear_cache()
        self.params = new
        self.cancel_all()
        self.delay.start(180 if self.grid._pending else 120)

    def reload_query(self):
        self.choices.clear()
        self.grid._provider_totals.clear()
        self.grid._refresh()
        for key in remote_targets(self.grid,self):
            self.start(key,True)

    def in_use(self,node):
        return any(self.grid.get_node(k) and node in self.grid.get_path(k)
                   for k in self.grid.loading_branches() if k is not None)

    def start(self,key,replace=False,retry=None):
        g = self.grid
        node = g.get_node(key)
        if not self.cfg.enabled or (key is not None and (not node or not node.branch)):
            return False
        b = self.branch(key)
        if self.delay.isActive():
            return False
        if b.request or (not replace and not b.more):
            return False
        if replace and protected(g,node,self.cfg.protect_changes):
            g.releaseBlocked.emit(key)
            return False
        offset = 0 if replace else len(self.children(key))
        limit = self.cfg.block_size
        if retry:
            offset,limit,replace = retry
        req = request(key,offset,limit,self.params,self.generation)
        b.request,b.retry,b.error = req,(offset,limit,replace),""
        self.queue.append(req)
        self.state(key,State.LOADING)
        self.pump()
        return req.request_id

    def pump(self):
        if self.pumping:
            return
        self.pumping = True
        try:
            self._pump()
        finally:
            self.pumping = False

    def _pump(self):
        while self.queue and len(self.active)<self.cfg.max_concurrent_requests:
            req = self.queue.popleft()
            key,rid = req.parent_id,req.request_id
            b = self.branches.get(key)
            if not b or b.request is not req:
                continue
            timer = QTimer(self)
            timer.setSingleShot(True)
            timer.timeout.connect(lambda i=rid:self.accept(i,None,"Tiempo de espera agotado"))
            timer.start(max(1,int(1000*self.cfg.request_timeout)))
            stop = Event()
            self.active[rid] = (req,timer,stop)
            cached = None if b.retry[2] else self.cache.get(self.cache.key(req))
            self.grid.loadStarted.emit(req)
            if rid not in self.active:
                continue
            if cached is not None:
                QTimer.singleShot(0,self,lambda i=rid,r=cached:self.accept(i,r,None))
            elif self.provider is None:
                self.grid.loadRequested.emit(req)
            else:
                self.pool.start(Worker(self.provider,req,self.delivery,stop))

    def finish(self,rid):
        req,timer,stop = self.active.pop(rid)
        stop.set()
        timer.stop()
        timer.deleteLater()
        return req

    def cancel(self,key,pump=True):
        b = self.branches.get(key)
        if not b or not b.request:
            return False
        req,b.request = b.request,None
        if req.request_id in self.active:
            self.finish(req.request_id)
        self.state(key,State.CANCELLED)
        self.grid.loadCancelled.emit(req)
        if pump:
            self.pump()
        return True

    def cancel_all(self):
        self.generation+=1
        self.delay.stop()
        self.queue.clear()
        for key in list(self.branches):
            self.cancel(key,False)

    def forget(self,removed):
        for n in removed:
            self.grid._tracker.forget(n.id)
            self.cancel(n.id,False)
            self.branches.pop(n.id,None)
            self.grid._provider_totals.pop(n.id,None)
        if removed:
            for errors in (self.grid._attempts,self.grid._formula_errors):
                for pair in list(errors):
                    if pair[0] not in self.grid.model.nodes:
                        del errors[pair]

    def release(self,key,tail=False):
        g = self.grid
        node = g.get_node(key)
        if not self.cfg.enabled or (key is not None and (not node or not node.branch)):
            return False
        if protected(g,node,self.cfg.memory.protect_changes if tail else self.cfg.protect_changes):
            g.releaseBlocked.emit(key)
            return False
        self.cancel(key,False)
        b = self.branch(key)
        start = b.blocks.pop() if tail and b.blocks else 0
        if not start:
            b.blocks.clear()
        self.applying = True
        try:
            if node and not start:
                g.collapse_node(key)
            self.forget(g.model.splice(node,start,[]))
            b.more,b.retry,b.error = True,None,""
            g._refresh()
            g.validate_all()
        finally:
            self.applying = False
        self.state(key,State.PARTIAL if start else State.UNLOADED)
        self.pump()
        g.branchReleased.emit(key)
        return True

    @Slot(str,object,object)
    def accept(self,rid,result,error):
        if rid not in self.active:
            return
        req = self.finish(rid)
        key,g = req.parent_id,self.grid
        b = self.branches[key]
        b.request = None
        try:
            if error is not None:
                raise ValueError(str(error))
            nodes,more = validate_page(req,result)
            parent = g.get_node(key)
            if b.retry[2] and protected(g,parent,self.cfg.protect_changes):
                g.releaseBlocked.emit(key)
                raise ValueError("Cambios pendientes")
            if req.offset and req.offset!=len(self.children(key)):
                raise ValueError("La rama cambió durante la carga")
            for id in nodes.keys() & g.model.nodes.keys():
                if req.offset or (parent and parent not in g.get_path(id)[:-1]):
                    raise ValueError(f"Nodo duplicado: {id}")
            if not all(isinstance(result.metadata.get(k,{}),dict) for k in ("totals","choices")):
                raise ValueError("Totales inválidos")
            if b.retry[2]:
                self.cache.invalidate(key)
            if self.cfg.cache.enabled:
                self.cache.put(self.cache.key(req),result)
                g.cacheChanged.emit()
            self.applying = True
            self.forget(g.model.splice(parent,req.offset,result.nodes))
            if not req.offset:
                b.blocks.clear()
            if result.nodes:
                b.blocks.append(req.offset)
            b.more,b.total,b.managed = more,result.total,True
            b.touched = monotonic_ns()
            b.retry = None
            self.choices.update(result.metadata.get("choices",{}))
            g._store_totals(key,result)
            if parent and not g.has_filters():
                parent.expanded = True
            g._refresh()
            g.validate_all()
        except Exception as exc:
            b.error = str(exc)
            self.state(key,State.ERROR)
            g.loadFailed.emit(req,b.error)
        else:
            self.state(key,State.PARTIAL if more else State.LOADED)
            g.loadProgress.emit(key,len(self.children(key)),b.total)
            g.loadFinished.emit(req,result)
        finally:
            self.applying = False
            self.pump()
        if not b.error:
            if g._over_limit():
                if g.release_unused() and self.restore:
                    self.restore = None
                    g.stateRestoreWarning.emit("La vista excede el límite de memoria")
            if self.restore:
                QTimer.singleShot(0,self,g._continue_restore)


class LazyAPI(Memory, ProviderTotals, Restore):
    _lazy = None

    def _init_lazy(self,config,provider):
        self._provider_totals = {}
        self._lazy = Manager(self,config or TreeLazyConfig(enabled=provider is not None),provider)

    def set_lazy_config(self,config):
        if not isinstance(config,TreeLazyConfig):
            raise TypeError("TreeLazyConfig")
        m = self._lazy
        if m.cfg.cache != config.cache:
            m.cache = BlockCache(config.cache)
            self.cacheChanged.emit()
        if not config.enabled:
            m.cancel_all()
        m.cfg = config
        m.pool.setMaxThreadCount(config.max_concurrent_requests)
        m.changed()
        m.pump()
        if config.enabled and self._over_limit():
            self.release_unused()

    def get_lazy_config(self):
        return self._lazy.cfg

    def set_data_provider(self,provider):
        if provider is not None and not callable(provider):
            raise TypeError("Proveedor inválido")
        m = self._lazy
        m.cancel_all()
        self.clear_cache()
        m.provider = provider
        if provider is not None and not m.cfg.enabled:
            from dataclasses import replace
            self.set_lazy_config(replace(m.cfg,enabled=True))
        for key,b in list(m.branches.items()):
            if b.managed and (key is None or m.grid.get_node(key)):
                m.start(key,True)

    def load_children(self,id=None):
        if id is not None and not self.get_node(id):
            return False
        return self._lazy.start(id) if not self._lazy.children(id) else False

    def load_more(self,id=None):
        return self._lazy.start(id)

    def reload_branch(self,id=None):
        return self._lazy.start(id,True)

    def release_branch(self,id):
        return self._lazy.release(id)

    def cancel_load(self,id):
        return self._lazy.cancel(id)

    def cancel_all_loads(self):
        self._lazy.cancel_all()

    def retry_load(self,id):
        b = self._lazy.branch(id)
        return self._lazy.start(id,b.retry[2],b.retry) if b.retry and not b.request else False

    def branch_info(self,id):
        b = self._lazy.branch(id)
        return TreeBranchInfo(id,b.state,len(self._lazy.children(id)),b.total,b.more,b.error)

    def is_loading(self,id):
        return self._lazy.branch(id).request is not None

    def has_more(self,id):
        return self._lazy.branch(id).more

    def loading_branches(self):
        return [k for k,b in self._lazy.branches.items() if b.request]

    def loaded_count(self):
        return len(self.model.records)

    def clear_cache(self):
        self._lazy.cache.invalidate()
        self.cacheChanged.emit()

    def invalidate_branch(self,id):
        self._lazy.cache.invalidate(id)
        self.cacheChanged.emit()

    def cache_info(self):
        return self._lazy.cache.info()

    def provide_data(self,request_id,result):
        queue = self._lazy.exports.get(request_id)
        if queue is not None:
            queue.put((result,None))
        else:
            self._lazy.reply.emit(request_id,result,None)

    def provide_error(self,request_id,error):
        queue = self._lazy.exports.get(request_id)
        if queue is not None:
            queue.put((None,str(error)))
        else:
            self._lazy.reply.emit(request_id,None,str(error))

    def request_cancelled(self,request_id):
        return request_id not in self._lazy.active and request_id not in self._lazy.exports
