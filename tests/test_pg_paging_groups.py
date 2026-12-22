from haeppycomplements.powergrid import ColumnDef, GroupConfig, PagingConfig, PowerGrid, PageResult


def test_local_full_group(qapp):
    g = PowerGrid([ColumnDef("area"), ColumnDef("n", type="number")], [["A", 5], ["A", 6]],
                  grouping=GroupConfig(["area"], subtotals={"n": "sum"}),
                  paging=PagingConfig(mode="paged", page_size=1))
    assert g.group_subtotal(("A",), "n") == 5
    g.set_summary_scope("filtered")
    assert g.group_subtotal(("A",), "n") == 11


def test_external_partial_not_used_as_global(qapp):
    g = PowerGrid([ColumnDef("area"), ColumnDef("n", type="number")],
                  grouping=GroupConfig(["area"], subtotals={"n": "sum"}),
                  paging=PagingConfig(mode="paged", page_size=1, source="external", summary_scope="filtered"))
    req = []
    g.pageRequested.connect(req.append)
    g.reload_data()
    assert req[-1].grouping == ("area",)
    g.set_page_result(PageResult(req[-1].request_id, [["A", 1]], 2))
    assert g.group_subtotal(("A",), "n") is None
    g.next_page()
    g.set_page_result(PageResult(req[-1].request_id, [["A", 2]], 2, group_summaries={("A",): {"n": 3}}))
    assert g.group_subtotal(("A",), "n") == 3
