from haeppycomplements.powergrid import ColumnDef, PowerGrid, PagingConfig


def test_local_order_before_slice(qapp):
    g = PowerGrid([ColumnDef("n", type="number")], [[i] for i in range(22)],
                  paging=PagingConfig(mode="paged", page_size=5))
    g.go_to_page(3)
    g.sort_by("n", "desc")
    assert g.current_page() == 1 and g.visible_rows() == [[i] for i in range(21, 16, -1)]
    g.set_filter("n", "ge", "10")
    assert g.total_row_count() == 12
    g.last_page()
    assert g.visible_rows() == [[11], [10]]
    g.clear_filters()
    assert g.current_page() == 1 and g.total_row_count() == 22


def test_local_load_more(qapp):
    g = PowerGrid([ColumnDef("id")], [[1], [2], [3]], paging=PagingConfig(mode="load_more", page_size=2))
    assert g.load_more() and g.visible_rows() == [[1], [2], [3]]
    assert not g.load_more()
    g.reload_data()
    assert g.loaded_row_count() == 2
