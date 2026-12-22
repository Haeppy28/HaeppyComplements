from haeppycomplements.powergrid import ColumnDef, PowerGrid
from haeppycomplements.powergrid import (
    GroupConfig, ConditionalRule, ConditionalStyle, PagingConfig, PageResult,
)


def test_group_rule_and_view(qapp):
    g = PowerGrid([ColumnDef("r"), ColumnDef("n", type="number", preserve_display=True)],
                  [["A", "(20.00)"], ["A", "10.00"], ["B", "2.00"]],
                  grouping=GroupConfig(["r"], subtotals={"n": "sum"}),
                  conditional_rules=[ConditionalRule("neg", "n", "lt", 0, ConditionalStyle("#ff0000"))])
    assert g.group_subtotal(("A",), "n") == -10
    assert g.matched_rules(0, "n")
    g.sort_by("n", "asc")
    view = g.create_view("Prueba")
    view["id"] = 1
    g.set_views([g.view_from_json(g.view_to_json(view))])
    g.sort_by("n", "desc")
    g.apply_view(1)
    assert g.visible_rows()[0][1] == "(20.00)"


def test_external_append(qapp):
    g = PowerGrid([ColumnDef("n", type="number", value_parser=float, preserve_display=True)],
                  paging=PagingConfig(mode="load_more", source="external", page_size=1))
    requests = []
    g.pageRequested.connect(requests.append)
    g.reload_data()
    g.set_page_result(PageResult(requests[-1].request_id, [["1.500"]], 2))
    g.load_more()
    g.set_page_result(PageResult(requests[-1].request_id, [["2.00"]], 2))
    assert g.model.cache(0).parsed == [1.5, 2]
    assert g.display_value(1, "n") == "2.00"
