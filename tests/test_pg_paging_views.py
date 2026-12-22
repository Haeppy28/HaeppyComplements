from haeppycomplements.powergrid import (
    ColumnDef, HeaderConfig, HeaderGroup, GroupConfig, PagingConfig, PowerGrid,
)


def test_view_v7(qapp):
    def make():
        return PowerGrid([ColumnDef("a"), ColumnDef("b")], [[1, 2], [3, 4]],
                         header_config=HeaderConfig([HeaderGroup("h", "Group", ["a", "b"])]),
                         frozen_count=1, grouping=GroupConfig(["a"]),
                         paging=PagingConfig(mode="paged", page_size=1, context="private"))
    g = make()
    g.next_page()
    g.set_summary_scope("filtered")
    view = dict(g.create_view("test"), id=3)
    assert g.save_state()["version"] == 2 and view["state"]["version"] == 7
    text = g.view_to_json(view)
    assert "private" not in text
    h = make()
    h.set_views([h.view_from_json(text)])
    h.apply_view(3)
    assert h.current_page() == 1 and h.get_paging().summary_scope == "filtered"
    assert h.header_levels() == 2 and h.is_grouped() and h.frozen_count() == 1
    assert not h.has_view_changes()
    h.set_page_size(2)
    assert h.has_view_changes()


def test_external_view_one_request(qapp):
    g = PowerGrid([ColumnDef("a")], paging=PagingConfig(mode="paged", source="external"))
    req = []
    g.pageRequested.connect(req.append)
    g.set_filter("a", "contains", "Test")
    state = g.save_state(True)
    g.clear_filters()
    req.clear()
    g.restore_state(state)
    assert len(req) == 1 and req[0].filters[0].text == "Test"
