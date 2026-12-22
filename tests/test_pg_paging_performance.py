from haeppycomplements.powergrid import ColumnDef, PagingConfig, PowerGrid, PageResult


def test_million_records_only_two_blocks_generated(qapp):
    g = PowerGrid([ColumnDef("id", is_key=True)], paging=PagingConfig(
        mode="paged", source="external", page_size=50))
    generated = []

    def provide(req):
        rows = [[i] for i in range(req.offset, req.offset + req.limit)]
        generated.extend(rows)
        g.set_page_result(PageResult(req.request_id, rows, 1_000_000))

    g.pageRequested.connect(provide)
    g.reload_data()
    assert g.total_pages() == 20000 and g.last_page()
    assert len(generated) == 100 and g.row_count() == 50
    assert g.rows()[-1] == [999999] and not g.cache_info()["pages"]
