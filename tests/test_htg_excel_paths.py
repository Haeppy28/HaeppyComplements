import pytest
from test_htg_api import grid
from haeppycomplements.haeppytreegrid import TreeExcelExportConfig as Config
openpyxl = pytest.importorskip("openpyxl")
from test_htg_excel_export import sheet


def test_paths(grid):
    s=sheet(grid,scope="leaves",include_path=True,path_headers=["Empresa"],include_formulas=True)
    assert list(s.values)[0][:3]==("Empresa","Nivel 2","Nombre")
    assert list(s.values)[1][:3]==("Empresa","Comercial","Norte")
    assert s["E5"].value=="=SUM(E2:E4)"
    assert sheet(grid,include_path=True)["A1"].value=="Nombre"
