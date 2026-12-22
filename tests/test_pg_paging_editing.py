import pytest
from haeppycomplements.powergrid import ColumnDef, PagingConfig, PowerGrid, PageResult, PageCacheConfig


def make():
    grid = PowerGrid([ColumnDef("id", is_key=True), ColumnDef("name", editable=True, required=True)],
                     editable=True, track_changes=True, paging=PagingConfig(mode="paged", source="external",
                     page_size=1, cache=PageCacheConfig(enabled=True)))
    grid.pageRequested.connect(lambda r: grid.set_page_result(PageResult(r.request_id, [[r.page, "old"]], 3)))
    grid.first_page()
    return grid


def test_pending_edits_and_revert(qapp):
    g = make()
    assert g.model.setData(g.model.index(0, 1), "new")
    g.next_page()
    assert g.changed_rows() == [[1, "new"]]
    assert g.original_row(1)["name"] == "old"
    assert g.get_changes()[0].current_value == "new"
    g.first_page()
    assert g.visible_rows() == [[1, "new"]]
    g.next_page()
    g.clear_page_cache()
    g.revert_cell(1, "name")
    assert not g.has_changes()
    g.first_page()
    assert g.visible_rows() == [[1, "old"]]


def test_accept_and_errors(qapp):
    g = make()
    assert not g.model.setData(g.model.index(0, 1), "")
    g.next_page()
    assert g.cell_error(1, "name")
    g.first_page()
    g.model.setData(g.model.index(0, 1), "saved")
    g.next_page()
    g.accept_changes()
    assert not g.has_changes() and not g.has_errors()
    assert not g.cache_info()["pages"]


def test_key_required(qapp):
    with pytest.raises(ValueError):
        PowerGrid([ColumnDef("x", editable=True)], editable=True,
                  paging=PagingConfig(mode="paged", source="external"))


def test_batch_revert_unloaded_rows_and_provider_guard(qapp):
    from dataclasses import replace
    g = make()
    for n in (1, 2, 3):
        g.go_to_page(n)
        g.model.setData(g.model.index(0, 1), f"edit {n}")
    assert len(g.get_changes()) == 3
    with pytest.raises(ValueError):
        g.set_paging(replace(g.get_paging(), context="other"))
    assert g.current_page() == 3
    g.revert_changes()
    assert not g.has_changes()
    g.first_page()
    assert g.rows() == [[1, "old"]]
