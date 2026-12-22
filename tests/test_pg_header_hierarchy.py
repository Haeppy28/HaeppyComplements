import pytest

from haeppycomplements.powergrid import ColumnDef, HeaderConfig, HeaderGroup, PowerGrid
from haeppycomplements.powergrid.core.header_engine import HeaderEngine


def test_deep_tree(qapp):
    group = HeaderGroup("third", "3", ["a"])
    for key in ("second", "first"):
        group = HeaderGroup(key, key, children=[group])
    g = PowerGrid([ColumnDef("a"), ColumnDef("b")], header_config=HeaderConfig([group]))
    assert g.header_levels() == 4
    assert g.header_path("a") == ("first", "second", "third")
    assert not g.header_path("b")
    g.set_header_levels(2)
    assert list(g._header_engine.bands()) == [(3, 29)]


def test_split_at_gap_unassigned_and_frozen_boundary():
    e = HeaderEngine(HeaderConfig([HeaderGroup("p", "Parent", ["a", "b", "c", "d"])]), set("abcdx"))
    columns = [("a", True, 0, 80), ("b", False, 82, 140),
               ("c", False, 140, 200), ("x", False, 200, 230), ("d", False, 230, 260)]
    assert e.spans(columns, 1) == [("p", True, 0, 80), ("p", False, 82, 200),
                                   ("p", False, 230, 260)]


@pytest.mark.parametrize("bad", [
    HeaderGroup("other", "Bad", ["missing"]),
    HeaderGroup("other", "Bad", ["x"]),
    HeaderGroup("a", "Duplicate", ["y"]),
    HeaderGroup("empty", "Empty"),
    HeaderGroup("blank", " ", ["y"]),
    HeaderGroup("bad", "Bad", "y"),
])
def test_atomic_rejection(qapp, bad):
    group = HeaderGroup("a", "A", ["x"])
    g = PowerGrid([ColumnDef("x"), ColumnDef("y")], header_config=HeaderConfig([group]))
    initial = g.get_header_config()
    with pytest.raises(ValueError):
        g.set_header_config(HeaderConfig([group, bad]))
    assert g.get_header_config() == initial
