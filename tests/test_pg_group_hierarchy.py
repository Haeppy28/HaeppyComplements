from haeppycomplements.powergrid import ColumnDef, GroupConfig, GroupLevel, PowerGrid


def table():
    return PowerGrid([ColumnDef("region"), ColumnDef("company"), ColumnDef("name")],
                     [["Norte", "Andina", "Ana"], ["Norte", "Horizonte", "María"],
                      ["Sur", "Horizonte", "Juan"], ["Sur", "Andina", "Diana"],
                      ["Centro", "Andina", "Luis"]])


def test_sur_always_precedes_andina(qapp):
    g = table()
    for order in (None, "asc", "desc") * 3:
        g.group_by("company")
        g.group_by(["region", "company"])
        g.sort_by("name", order)
        g.collapse_group(("Norte",))
        g.collapse_group(("Centro",))
        assert g.table_view.model().entries == [
            ("header", ("Norte",)), ("header", ("Sur",)),
            ("header", ("Sur", "Andina")), ("data", 3),
            ("header", ("Sur", "Horizonte")), ("data", 2),
            ("header", ("Centro",))]
        g.set_filter("company", "eq", "Andina")
        assert g.visible_detail_count() == 1
        assert g.group_rows(("Sur", "Andina")) == [["Sur", "Andina", "Diana"]]
        g.clear_filters()
        assert not g.is_group_expanded(("Centro",))


def test_three_levels_and_independent_paths(qapp):
    g = table()
    g.set_grouping(GroupConfig(["region", GroupLevel("company", expanded=False), "name"]))
    assert g.visible_detail_count() == 0
    g.expand_level(1)
    g.collapse_group(("Sur", "Andina"))
    assert g.visible_detail_count() == 4
    assert g.is_group_expanded(("Norte", "Andina"))
    assert g.get_group(("Sur", "Andina", "Diana")).parent_path == ("Sur", "Andina")
    assert len(g.group_children(("Sur",))) == 2
    g.collapse_level(0)
    g.expand_level(0)
    assert g.visible_detail_count() == 4
    g.set_filter("name", "eq", "absent")
    assert not g.get_groups() and g.table_view.model().rowCount() == 0
