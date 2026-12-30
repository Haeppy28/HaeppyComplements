import pytest
from datetime import date
from haeppycomplements.powergrid import ColumnDef, PowerGrid, SummaryCalculation, PagingConfig
from haeppycomplements.haeppytreegrid import HaeppyTreeGrid, TreeNode

RATIO = SummaryCalculation("spent", "divide", "budget", "percentage")


@pytest.fixture(params=["flat", "tree"])
def budget(qtbot, request):
    cols = [ColumnDef("name", "Regional", width=160),
            ColumnDef("budget", "Presupuesto", type="number", summary="sum"),
            ColumnDef("spent", "Ejecutado", type="number", summary="sum"),
            ColumnDef("rate", "Cumplimiento", type="number"),
            ColumnDef("day", "Fecha", type="date", format="dd/MM/yyyy")]
    rows = [dict(name=n, budget=b, spent=s, day=date(y, m, i))
            for i, (n,b,s,y,m) in enumerate([("Sur",200,210,2025,1),
                ("Norte",300,100,2025,1), ("Este",1000,910,2026,2)],1)]
    if request.param == "flat":
        widget = PowerGrid(cols,rows,summary=True)
    else:
        nodes = [TreeNode(str(i), r["name"], data=r) for i,r in enumerate(rows)]
        widget = HaeppyTreeGrid(cols, nodes=[TreeNode("root","Empresa",nodes,expanded=True)])
    qtbot.addWidget(widget)
    widget.set_summary_calculation("rate",RATIO)
    return widget


def test_ratio(budget):
    assert budget.summary_value("rate") == "81,33 %"
    assert budget.summary_raw_value("rate") == pytest.approx(1220/1500)
    assert "Ejecutado" in budget._summary_bar.cells[3].toolTip()
    budget.set_filter("name","contains","Sur")
    assert budget.summary_value("rate") == "105,00 %"
    budget.set_summary("spent",None)
    assert budget.summary_value("rate") == "—"
    budget.set_summary("spent","sum")
    assert budget.summary_value("rate") == "105,00 %"
    budget.set_summary("rate","count")
    assert budget.summary_calculation("rate") is None


@pytest.mark.parametrize("op,value", [("divide",1220/1500),("add",2720),
                                       ("subtract",-280),("multiply",1830000)])
def test_operations(budget,op,value):
    budget.set_summary_calculation("rate", SummaryCalculation("spent",op,"budget"))
    assert budget.summary_raw_value("rate") == pytest.approx(value)


def test_invalid(budget):
    with pytest.raises(ValueError):
        budget.set_summary_calculation("spent", RATIO)
    with pytest.raises(ValueError):
        budget.set_summary_calculation("spent", SummaryCalculation("rate","add","budget"))
    assert RATIO.evaluate({"budget":0,"spent":2}.get) is None
    assert RATIO.display(None) == "—"
    with pytest.raises(ValueError):
        SummaryCalculation("spent","execute","rate")


def test_page_scope(budget):
    if isinstance(budget, PowerGrid):
        budget.set_paging(PagingConfig(mode="paged",page_size=1))
        assert budget.summary_value("rate") == "105,00 %"
        budget.set_summary_scope("filtered")
    else:
        budget.set_filter("name","contains","Sur")
        budget.set_summary_scope("all")
    assert budget.summary_value("rate") == "81,33 %"


def test_remote_totals(budget):
    if isinstance(budget, PowerGrid):
        from haeppycomplements.powergrid import PageResult
        budget.pageRequested.connect(lambda req: budget.set_page_result(
            PageResult(req.request_id,[["Sur",200,210,None,None]],12,
                       summaries={"budget":800,"spent":400})))
        budget.set_paging(PagingConfig(mode="paged",page_size=1,source="external"))
        budget.first_page()
        budget.set_summary_scope("filtered")
    else:
        budget.set_provider_totals({"budget":800,"spent":400})
        budget.set_summary_scope("provider")
    assert budget.summary_value("rate")=="50,00 %"
