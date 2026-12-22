from haeppycomplements.powergrid import ColumnDef, PowerGrid, PagingConfig, PageResult


def test_external_scope(qapp):
    g = PowerGrid([ColumnDef("x", type="number", summary="sum", format="#,##0")], summary=True,
                  paging=PagingConfig(mode="paged", page_size=1, source="external"))
    g.pageRequested.connect(lambda r: g.set_page_result(PageResult(r.request_id, [[4]], 10,
                                                                   summaries={"x": 45})))
    g.first_page()
    assert g.summary_value("x") == "4"
    g.set_summary_scope("filtered")
    assert g.summary_value("x") == "45"
