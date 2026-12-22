from PySide6.QtTest import QTest
from haeppycomplements.powergrid import ColumnDef, PowerGrid, PagingConfig, PageResult


def test_external_append_without_reset(qapp):
    g = PowerGrid([ColumnDef("x")], paging=PagingConfig(mode="load_more", source="external", page_size=3))
    g.pageRequested.connect(lambda r: g.set_page_result(PageResult(
        r.request_id, [[i] for i in range(r.offset, min(7, r.offset + r.limit))], 7)))
    g.reload_data()
    resets = []
    g.model.modelReset.connect(lambda: resets.append(1))
    g.load_more()
    g.load_more()
    assert not resets and g.visible_rows() == [[i] for i in range(7)]
    assert not g.has_next_page()


def test_fill_and_scroll(qapp):
    g = PowerGrid([ColumnDef("x")], [[i] for i in range(55)],
                  paging=PagingConfig(mode="infinite", page_size=5, load_threshold=0))
    g.resize(480, 360)
    g.show()
    QTest.qWait(200)
    bar = g.table_view.verticalScrollBar()
    assert bar.maximum() > 0 and g.loaded_row_count() < 55
    old = g.loaded_row_count()
    bar.setValue(bar.maximum())
    QTest.qWait(100)
    assert g.loaded_row_count() > old
    g.close()
