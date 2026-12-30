from uuid import uuid4
from copy import deepcopy
from .lazy_types import TreeLoadRequest


def query(grid, cfg, export=False):
    filters = {}
    if cfg.remote_filters or export:
        for key,col in grid._index.items():
            op,text = grid.filter_of(key)
            values = grid.model.proxy.get_value_filter(col)
            if text or values is not None:
                filters[key] = dict(operator=op,text=text,values=sorted(values) if values is not None else None)
    return (grid.input.text() if cfg.remote_search or export else "", filters,
            grid.sort_state() if cfg.remote_sort or export else None)


def request(parent,offset,limit,params,generation,purpose="load"):
    return TreeLoadRequest(uuid4().hex,parent,offset,limit,*deepcopy(params),generation,purpose)
