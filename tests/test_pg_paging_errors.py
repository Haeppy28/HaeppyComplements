from haeppycomplements.powergrid import ColumnDef, PagingConfig, PowerGrid, PageResult, PageError


def test_late_retry_cancel(qapp):
    g = PowerGrid([ColumnDef("a")], paging=PagingConfig(mode="paged", source="external", page_size=1))
    req = []
    g.pageRequested.connect(req.append)
    g.reload_data()
    g.set_filter("a", "contains", "Test")
    assert not g.set_page_result(PageResult(req[0].request_id, [["old"]], 1))
    assert g.set_page_result(PageResult(req[-1].request_id, [["Test"]], 2))
    g.next_page()
    g.set_page_error(PageError(req[-1].request_id, "Timeout"))
    assert g.visible_rows() == [["Test"]] and not g.is_loading()
    assert g.retry_request() and req[-1].reason == "retry"
    assert g.cancel_request()
    assert not g.set_page_error(PageError(req[-1].request_id, "Old"))


def test_invalid_result(qapp):
    g = PowerGrid([ColumnDef("a")], paging=PagingConfig(mode="paged", source="external"))
    req = []
    g.pageRequested.connect(req.append)
    g.reload_data()
    assert not g.set_page_result(PageResult(req[0].request_id, [[1]]))
    assert g.page_info().error and not g.is_loading()


def test_duplicate_keys_keep_current_page(qapp):
    g = PowerGrid([ColumnDef("id", is_key=True)], track_changes=True,
                  paging=PagingConfig(mode="paged", source="external", page_size=2))
    req = []
    g.pageRequested.connect(req.append)
    g.first_page()
    g.set_page_result(PageResult(req[-1].request_id, [[1], [2]], 4))
    g.next_page()
    assert not g.set_page_result(PageResult(req[-1].request_id, [[3], [3]], 4))
    assert g.current_page() == 1 and g.rows() == [[1], [2]]
    assert not g.is_loading() and g.page_info().error
