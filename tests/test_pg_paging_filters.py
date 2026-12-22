from haeppycomplements.powergrid import ColumnDef, PagingConfig, PowerGrid, PageResult


def test_global_criteria_no_second_sort(qapp):
    g = PowerGrid([ColumnDef("x")], paging=PagingConfig(mode="paged", source="external"))
    requests = []
    g.pageRequested.connect(requests.append)
    g.set_filter("x", "contains", "A")
    g.sort_by("x", "desc")
    r = requests[-1]
    assert r.filters[0].text == "A" and r.sort.order == "desc"
    g.set_page_result(PageResult(r.request_id, [["A1"], ["A2"]], 2))
    assert g.visible_rows() == [["A1"], ["A2"]]
    vals = []
    g.filterValuesRequested.connect(vals.append)
    g._open_value_filter(0)
    assert not vals[0].filters and vals[0].filter_column == "x"
    g.clear_filters()
    assert not g.set_filter_values(vals[0].request_id, ["A1"])


def test_global_values_popup(qapp):
    g = PowerGrid([ColumnDef("x")], paging=PagingConfig(mode="paged", source="external"))
    req = []
    g.filterValuesRequested.connect(req.append)
    g._open_value_filter(0)
    assert g.set_filter_values(req[0].request_id, ["A", "B"])
    g._options_popup.close()
    g._on_value_filter(0, ["B"])
    assert g.proxy.get_value_filter(0) == {"B"}
    g.close()
