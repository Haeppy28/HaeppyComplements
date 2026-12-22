from haeppycomplements.powergrid import ColumnDef, GroupConfig, HeaderConfig, HeaderGroup, PowerGrid


def test_layout_and_frozen_scroll(qapp):
    config = HeaderConfig([HeaderGroup("first", "First", ["a", "b"]),
                           HeaderGroup("last", "Last", ["c", "d", "e"])])
    g = PowerGrid([ColumnDef(k, width=140) for k in "abcde"], [["x"] * 5],
                  header_config=config, frozen_count=1, summary=True)
    g.resize(490, 350)
    g.show()
    qapp.processEvents()
    bands = g._header_bands
    assert g._frozen_view.y() == g.table_view.y() == bands.height()
    assert [key for key, _ in bands.fragments()] == ["first", "first", "last"]
    g.set_column_width("a", 155)
    scroll = g.table_view.horizontalScrollBar()
    scroll.setValue(scroll.maximum())
    qapp.processEvents()
    fragments = list(bands.fragments())
    assert fragments[0][1].width() == 155 and fragments[-1][0] == "last"
    g.unfreeze_columns()
    scroll.setValue(0)
    g.set_column_visible("a", False)
    g.set_column_visible("b", False)
    assert [key for key, _ in bands.fragments()] == ["last"]
    g.set_column_visible("a", True)
    g.move_column("a", 2)
    assert [key for key, _ in bands.fragments()] == ["last", "first", "last"]
    g.close()


def test_data_state_preserved(qapp):
    g = PowerGrid([ColumnDef("a", is_key=True), ColumnDef("b", editable=True)],
                  [["x", "B"], ["y", "C"]], editable=True, track_changes=True)
    g.set_filter("a", "contains", "x")
    g.sort_by("b", "desc")
    g.set_grouping(GroupConfig(["a"]))
    g.set_header_config(HeaderConfig([HeaderGroup("one", "One", ["a", "b"])]))
    g.set_header_levels(1)
    g.set_header_levels(2)
    assert g.model.setData(g.model.index(0, 1), "New")
    assert g.changed_cells() == [("x", "b")]
    assert g.visible_row_count() == 1 and g.is_grouped()
    assert g.sort_state() == ("b", "desc")
