from test_htg_api import grid
def test_copy(grid,qapp):
    grid.set_column_visible("code",False)
    grid.set_filter("amount","lt","0")
    grid.copy_table()
    lines=qapp.clipboard().text().splitlines()
    assert lines[0]=="Nombre\tSaldo"
    assert lines[-1]=="        Sur\t-5"
    assert len(lines)==4
