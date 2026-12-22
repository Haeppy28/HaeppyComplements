from haeppycomplements.powergrid import ColumnDef, PowerGrid


def test_single_refresh_for_combined_view(qapp):
    g = PowerGrid([ColumnDef("a", type="number"), ColumnDef("b"), ColumnDef("c")],
                  [[n, str(n % 2), "X"] for n in range(20000)])
    g.set_filter("a", "ge", "10000")
    g.set_filter("b", "eq", "0")
    g.proxy.set_value_filter(2, {"X"})
    g.sort_by("a", "desc")
    g.set_views([dict(g.create_view("combined"), id=1)])
    g.reset_view()
    refreshes, filters = [], []
    g.proxy.refreshed.connect(lambda: refreshes.append(True))
    g.filtersChanged.connect(lambda: filters.append(True))
    g.apply_view(1)
    assert len(refreshes) == len(filters) == 1
    assert g.visible_row_count() == 5000 and g.visible_rows()[0][0] == 19998
