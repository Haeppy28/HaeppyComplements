from test_htg_lazy_provider import TreeLazyConfig, HaeppyTreeGrid, ColumnDef
import pytest


@pytest.mark.parametrize("args",[{"block_size":0},{"max_concurrent_requests":-1},{"request_timeout":0},
                                 {"auto_load":1},{"cache":{}},{"prefetch_threshold":-1}])
def test_invalid(args):
    with pytest.raises((ValueError,TypeError)):
        TreeLazyConfig(**args)


def test_disabled(qapp):
    g=HaeppyTreeGrid([ColumnDef("name")])
    assert not g.load_children(None)
    g.deleteLater()
