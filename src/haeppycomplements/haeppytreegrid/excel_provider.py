"""Stream a provider forest to a disk-backed spool, independent of the live model."""
import json
import sqlite3
from contextlib import closing
from copy import copy
from datetime import date,datetime
from decimal import Decimal
from queue import Queue,Empty
from time import monotonic
from types import SimpleNamespace as Record

from PySide6.QtCore import QObject, Signal, QThread, QCoreApplication
from ..powergrid.core.model import TableModel
from ..powergrid.core.conditional_engine import ConditionalEngine
from ..powergrid.features.excel_export import _cell_value
from ..powergrid.features.summaries import BAR_LABELS
from .lazy_query import request,query
from .lazy_provider import validate_page
from .excel_export import render


class Bridge(QObject):
    requested = Signal(object)

    def __init__(self,grid):
        super().__init__()
        self.requested.connect(grid.loadRequested)
        self.pending = grid._lazy.exports
        self.timeout = grid.get_lazy_config().request_timeout

    def fetch(self,req,check):
        queue = Queue()
        self.pending[req.request_id] = queue
        deadline = monotonic()+self.timeout
        try:
            self.requested.emit(req)
            while True:
                check()
                try:
                    result,error = queue.get(timeout=.03)
                except Empty:
                    if monotonic()>deadline:
                        raise TimeoutError("El proveedor de Excel no respondió")
                    if QThread.currentThread()==self.thread():
                        QCoreApplication.processEvents()
                    continue
                if error is not None:
                    raise ValueError(error)
                return result
        finally:
            self.pending.pop(req.request_id,None)


def prepare(grid,snap):
    if not grid.get_lazy_config().enabled:
        raise ValueError("La exportación remota requiere carga diferida")
    snap.provider = grid._lazy.provider
    snap.bridge = None if snap.provider else Bridge(grid)
    snap.query = query(grid,grid.get_lazy_config(),True)
    snap.generation = grid._lazy.generation
    snap.limit = max(grid.get_lazy_config().block_size,snap.config.block_size)
    snap.roots = [] if None in grid._lazy.branches else [
        Record(id=n.id,text=n.text,branch=n.branch,data=dict(n.data or {}),children=[])
        for n in grid.model.roots]
    snap.expanded = {n.id:n.expanded for n in grid.model.nodes.values() if n.branch}
    snap.defs = [copy(c) for c in grid._columns]
    snap.indices = dict(grid._index)
    snap.rules = grid.get_rules()
    snap.bars = grid._progress.copy()
    snap.expected.clear()


def encode(value):
    if isinstance(value,(date,datetime,Decimal)):
        return {"__htg_type":type(value).__name__,"value":str(value)}
    raise TypeError(f"Tipo no exportable: {type(value).__name__}")


def decode(d):
    if set(d)=={"__htg_type","value"}:
        convert = {"Decimal":Decimal,"date":date.fromisoformat,"datetime":datetime.fromisoformat}
        return convert[d["__htg_type"]](d["value"])
    return d


class Totals:
    def __init__(self,keys,ops):
        self.ops = dict(zip(keys,ops))
        self.counts = dict.fromkeys(keys,0)
        self.values = {}

    def add(self,data):
        for k,op in self.ops.items():
            v = data.get(k)
            if not op or v is None or v=="":
                continue
            self.counts[k]+=1
            if op in ("sum","avg"):
                self.values[k]=self.values.get(k,0)+v
            elif op in ("min","max"):
                self.values[k]=(min if op=="min" else max)(self.values.get(k,v),v)
            elif op=="distinct":
                self.values.setdefault(k,set()).add(v)

    def result(self):
        out={}
        for k,op in self.ops.items():
            if op=="count":
                out[k]=self.counts[k]
            elif op=="distinct":
                out[k]=len(self.values.get(k,()))
            elif k in self.values:
                out[k]=self.values[k]/self.counts[k] if op=="avg" else self.values[k]
        return out


class Spool:
    def __init__(self,db,snap,check,progress,warn):
        self.db,self.snap,self.check,self.progress,self.warn=db,snap,check,progress,warn
        db.execute("CREATE TABLE rows (seq INTEGER PRIMARY KEY, id TEXT UNIQUE, data TEXT)")
        self.maximum=self.size=self.visited=0
        self.total=Totals(snap.keys,[s.op for s in snap.summary])
        self.keys=snap.keys.copy()
        self.engine=ConditionalEngine(snap.indices,lambda *args:warn(str(args[-1])))
        self.engine.install(snap.rules)
        self.overrides={}

    def children(self,key):
        offset=0
        while True:
            self.check()
            s=self.snap
            req=request(key,offset,s.limit,s.query,s.generation,"export")
            res=s.provider(req) if s.provider else s.bridge.fetch(req,self.check)
            _,more=validate_page(req,res)
            if res.aggregates:
                self.overrides[key]=res.aggregates
            yield from res.nodes
            offset+=len(res.nodes)
            if not more:
                break

    def walk(self,nodes,parents=(),hidden=False):
        s=self.snap
        cfg=s.config
        for node in nodes:
            self.check()
            if any(node.id==p[0] for p in parents):
                raise ValueError("Ciclo del proveedor")
            branch=node.branch
            data=dict(node.data or {})
            data[s.defs[0].key]=node.text
            emit=not (branch and cfg.scope=="leaves") and not (cfg.scope=="visible" and hidden)
            collapsed=branch and not s.expanded.get(node.id,True)
            seq=self.db.execute("INSERT INTO rows(id) VALUES (?)",(node.id,)).lastrowid
            if branch:
                totals=Totals(self.keys,s.ops)
                group=(node.id,node.text,totals)
                self.walk(node.children or self.children(node.id),parents+(group,),hidden or collapsed)
                data.update(totals.result())
                data.update(self.overrides.pop(node.id,{}))
                if any(op=="custom" and k not in data for k,op in zip(self.keys,s.ops)):
                    raise ValueError("Falta una consolidación personalizada del proveedor")
            else:
                self.total.add(data)
                s.expected[None]+=1
                for parent,_,totals in parents:
                    s.expected[parent]+=1
                    totals.add(data)
                self.maximum=max(self.maximum,len(parents))
            if emit:
                payload=[data,branch,hidden,collapsed,[(k,text) for k,text,_ in parents]]
                self.db.execute("UPDATE rows SET data=? WHERE seq=?",(json.dumps(payload,default=encode),seq))
                self.size+=1
            self.visited+=1
            if self.visited%cfg.block_size==0:
                self.progress(self.visited,0)

    def __len__(self):
        return self.size

    def __iter__(self):
        s=self.snap
        cfg=s.config
        src=Record(model=TableModel(s.defs),config=cfg)
        cursor=self.db.execute("SELECT id,data FROM rows WHERE data IS NOT NULL ORDER BY seq")
        while True:
            self.check()
            block=cursor.fetchmany(cfg.block_size)
            if not block:
                break
            records=[json.loads(body,object_hook=decode) for _,body in block]
            src.model.set_rows([record[0] for record in records])
            for i,(data,branch,hidden,collapsed,parents) in enumerate(records):
                cells=[]
                for key in self.keys:
                    col=s.indices[key]
                    value,fmt,align=_cell_value(src,i,col,s.defs[col])
                    style=None
                    if cfg.include_conditional_formatting:
                        style=self.engine.resolve(src.model,i,col,data if branch else None)
                    bar=s.bars.get(col) if cfg.include_progress_bars and cfg.value_mode!="display" else None
                    cells.append(Record(value=value,fmt=fmt,align=align,style=style,bar=bar,scale=1))
                yield Record(id=block[i][0],branch=branch,hidden=hidden,collapsed=collapsed,
                    depth=0 if cfg.scope=="leaves" else len(parents),parents=[p[0] for p in parents],
                    path=[p[1] for p in parents] if s.depth else [],cells=cells)


def render_provider(snap,check,progress,warn):
    with closing(sqlite3.connect("")) as db:
        spool=Spool(db,snap,check,progress,warn)
        spool.walk(snap.roots or spool.children(None))
        cfg=snap.config
        if cfg.scope=="leaves" and cfg.include_path:
            n=snap.depth=spool.maximum
            titles=[cfg.path_headers[i] if i<len(cfg.path_headers) else f"Nivel {i+1}" for i in range(n)]
            snap.keys=[object() for _ in titles]+snap.keys
            snap._key_index={k:i for i,k in enumerate(snap.keys)}
            snap.widths=[150]*n+snap.widths
            snap.columns=[Record(title=t) for t in titles]+snap.columns
            snap.frozen+=n
        totals=spool.total.result()
        for key,data in zip(spool.keys,snap.summary):
            data.value=totals.get(key)
            if data.op and cfg.value_mode=="display":
                data.value=f"{BAR_LABELS[data.op]} {data.value}"
        snap.rows=spool
        return render(snap,check,progress,warn)
