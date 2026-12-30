from test_htg_editing import editable
from haeppycomplements.haeppytreegrid import ConditionalRule, ProgressStyle


def test_refresh_on_edit(editable):
    g = editable
    g.set_frozen_count(2)
    g.set_progress_style("share",ProgressStyle())
    rule = ConditionalRule("alert","share","gt",40)
    g.add_rule(rule)
    assert not g.matched_rules("a","share")
    g.set_cell_value("a","share",50)
    assert g.matched_rules("a","share") == [rule]
    g.revert_changes()
    assert not g.matched_rules("a","share")
