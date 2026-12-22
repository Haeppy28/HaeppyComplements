from haeppycomplements.powergrid import ColumnDef, PowerGrid
def test_callbacks_cached_during_sort_filter_and_export(qapp, tmp_path):
    calls = []
    g = PowerGrid([ColumnDef("n", type="number", display_formatter=lambda n: str(n),
                  value_parser=lambda v: calls.append(v) or float(v))],
                  [[str(i)] for i in range(2500)])
    g.sort_by("n", "desc")
    g.set_filter("n", "ge", "10")
    g.sort_by("n", "asc")
    assert g.export_excel(tmp_path / "many.xlsx", open_file=False)
    assert len(calls) == 2501


def test_incremental_changes(qapp):
    calls = []
    g = PowerGrid([ColumnDef("x", sort_key=lambda x: calls.append(x) or x)], [["A"], ["B"]])
    g.model.append_row(["C"])
    g.model.remove_row(0)
    assert calls == ["A", "B", "C"]
    assert g.sort_value(0, "x") == "B"
