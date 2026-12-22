import pytest
from haeppycomplements.powergrid import ColumnDef, PowerGrid, PagingConfig


@pytest.mark.parametrize("bad", [dict(page_size=0), dict(mode="bad"), dict(source="bad"),
                                 dict(page_sizes=[]), dict(summary_scope="bad"), dict(load_threshold=-1)])
def test_invalid_config(bad):
    with pytest.raises(ValueError):
        PagingConfig(**bad)


def test_runtime(qapp):
    g = PowerGrid([ColumnDef("id")], [[i] for i in range(13)])
    assert g.paging_bar is None
    g.set_paging(PagingConfig(mode="paged", page_size=5))
    assert g.page_info().total_pages == 3
    assert g.last_page() and g.loaded_row_count() == 3
    assert not g.next_page() and not g.go_to_page(0)
    assert g.previous_page() and g.current_page() == 2
    g.set_page_size(10)
    assert g.current_page() == 1 and g.total_pages() == 2
    g.set_navigation_visible(False)
    assert g.paging_bar.isHidden()
    g.clear_paging()
    assert g.visible_row_count() == 13 and g.paging_bar.isHidden()


def test_empty(qapp):
    g = PowerGrid([ColumnDef("id")], paging=PagingConfig(mode="paged"))
    assert g.total_pages() == 0 and not g.has_next_page()
    assert not g.paging_bar.jump.isEnabled()
    g.set_rows([[5]])
    assert g.loaded_row_count() == g.total_pages() == 1
