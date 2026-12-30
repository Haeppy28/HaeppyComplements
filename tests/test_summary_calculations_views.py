import json
from test_summary_calculations import budget, RATIO, PowerGrid


def test_persist(budget):
    state = json.loads(json.dumps(budget.save_state()))
    assert state["summary_calculations"]["rate"]["operation"] == "divide"
    budget.clear_summary_calculation("rate")
    previous = budget.save_state()
    budget.restore_state(state)
    assert budget.summary_calculation("rate") == RATIO
    assert budget.summary_value("rate") == "81,33 %"
    budget.restore_state(previous)
    assert budget.summary_calculation("rate") is None


def test_view_json(budget):
    if isinstance(budget,PowerGrid):
        view = budget.create_view("Cumplimiento")
        view["id"] = "rate"
        view = budget.view_from_json(budget.view_to_json(view))
        budget.set_views([view])
        budget.clear_summary_calculation("rate")
        budget.apply_view("rate")
    else:
        budget.restore_state(json.loads(json.dumps(budget.save_state())))
    assert budget.summary_calculation("rate") == RATIO
