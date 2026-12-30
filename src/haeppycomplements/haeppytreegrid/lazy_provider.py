from ..haeppytree.nodes import index_nodes
from .lazy_types import TreeLoadResult


def validate_page(req, result):
    if not isinstance(result,TreeLoadResult):
        raise TypeError("Se requiere TreeLoadResult")
    result.nodes = list(result.nodes)
    nodes,_,_ = index_nodes(result.nodes)
    if len(result.nodes)>req.limit:
        raise ValueError("Bloque mayor que el solicitado")
    end = req.offset+len(result.nodes)
    if result.total is not None and (type(result.total) is not int or result.total<end):
        raise ValueError("Total incompatible con el bloque")
    if not isinstance(result.metadata,dict) or not isinstance(result.aggregates,dict):
        raise TypeError("Metadatos o totales inválidos")
    if result.has_more is not None and type(result.has_more) is not bool:
        raise ValueError("has_more")
    more = result.has_more
    if more is None:
        more = end<result.total if result.total is not None else len(result.nodes)==req.limit
    if (more and not result.nodes) or (result.total is not None and more!=(end<result.total)):
        raise ValueError("Paginación incoherente")
    for n in nodes.values():
        if n.data is not None and not isinstance(n.data,dict):
            raise TypeError("TreeNode.data")
    return nodes,more
