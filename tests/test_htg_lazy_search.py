from test_htg_lazy_provider import lazy, page, connect
from dataclasses import replace


def test_remote(lazy,qtbot):
    lazy.set_lazy_config(replace(lazy.get_lazy_config(),remote_search=True))
    calls=[]
    lazy.loadRequested.connect(calls.append)
    rid=lazy.load_children("A")
    lazy.search("Centro")
    assert lazy.request_cancelled(rid)
    qtbot.waitUntil(lambda:len(calls)==3)
    assert calls[-1].search=="Centro"
    lazy.provide_data(rid,page(calls[0]))
    assert lazy.loaded_count()==0


def test_ancestor_path(lazy,qtbot):
    from haeppycomplements.haeppytreegrid import TreeNode, TreeLoadResult
    lazy.set_lazy_config(replace(lazy.get_lazy_config(),remote_search=True))
    def answer(r):
        nodes=[TreeNode("C","Área",[TreeNode("D","Prueba")])] if r.parent_id=="A" else []
        lazy.provide_data(r.request_id,TreeLoadResult(nodes,total=len(nodes)))
    lazy.loadRequested.connect(answer)
    lazy.search("Prueba")
    qtbot.waitUntil(lambda:lazy.loaded_count()==1)
    assert [n.id for n in lazy.visible_nodes()]==["A","C","D"]
