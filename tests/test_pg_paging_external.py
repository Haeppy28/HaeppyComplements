from threading import Thread

from haeppycomplements.powergrid import ColumnDef, PowerGrid, PagingConfig, PageResult


def test_unknown_total_and_duplicate(qapp):
    g = PowerGrid([ColumnDef("id")], paging=PagingConfig(mode="paged", source="external", page_size=2))
    requests = []
    g.pageRequested.connect(requests.append)
    g.first_page()
    assert not g.first_page() and len(requests) == 1
    g.set_page_result(PageResult(requests[0].request_id, [[1], [2]], has_more=True))
    assert g.total_pages() is None and not g.last_page()
    g.next_page()
    assert requests[-1].offset == 2
    g.set_page_result(PageResult(requests[-1].request_id, [[3]], has_more=False))
    assert not g.next_page() and g.has_previous_page()


def test_thread_delivery(qapp):
    g = PowerGrid([ColumnDef("x")], paging=PagingConfig(mode="paged", source="external", auto_load=True))
    req = []
    g.pageRequested.connect(req.append)
    qapp.processEvents()
    job = Thread(target=g.set_page_result, args=(PageResult(req[0].request_id, [[5]], 1),))
    job.start()
    job.join()
    assert g.is_loading()
    qapp.processEvents()
    assert g.visible_rows() == [[5]] and not g.is_loading()


def test_new_target_wins_and_signals_are_balanced(qapp):
    g = PowerGrid([ColumnDef("id")], paging=PagingConfig(mode="paged", source="external", page_size=1))
    req, cancelled, loading = [], [], []
    g.pageRequested.connect(req.append)
    g.requestCancelled.connect(cancelled.append)
    g.loadingChanged.connect(loading.append)
    g.first_page()
    g.set_page_result(PageResult(req[0].request_id, [[1]], 3))
    g.next_page()
    g.last_page()
    assert cancelled == [req[1].request_id]
    assert g.set_page_result(PageResult(req[2].request_id, [[3]], 3))
    assert not g.set_page_result(PageResult(req[1].request_id, [[2]], 3))
    assert g.current_page() == 3 and g.rows() == [[3]]
    assert loading == [True, False] * 3
