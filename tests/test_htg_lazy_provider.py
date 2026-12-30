import pytest
from haeppycomplements.haeppytreegrid import (HaeppyTreeGrid,ColumnDef,TreeNode,TreeLazyConfig,
    TreeLoadResult,TreeLoadState,TreeCacheConfig,TreeMemoryConfig)


def page(r,total=5):
    return TreeLoadResult([TreeNode(f"{r.parent_id}-{i}",f"Centro {i}",data={"v":i+1})
        for i in range(r.offset,min(r.offset+r.limit,total))],total=total)


@pytest.fixture
def lazy(qtbot):
    g=HaeppyTreeGrid([ColumnDef("name"),ColumnDef("v",type="number",format="#,##0",summary="sum",editable=True)],
        nodes=[TreeNode(k,k,droppable=True) for k in ["A","B"]],lazy_config=TreeLazyConfig(enabled=True,block_size=2),
        editable=True,track_changes=True,drag_drop=True)
    qtbot.addWidget(g)
    g.set_aggregation("v","sum")
    yield g
    g.cancel_all_loads()


def connect(grid):
    calls=[]
    def receive(r):
        calls.append(r)
        grid.provide_data(r.request_id,page(r))
    grid.loadRequested.connect(receive)
    return calls


def test_function(lazy,qtbot):
    lazy.set_data_provider(page)
    lazy.load_children("A")
    qtbot.waitUntil(lambda:lazy.loaded_count()==2)
    assert lazy.branch_info("A").total==5
