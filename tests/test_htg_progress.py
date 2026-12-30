from test_htg_api import grid
import pytest
from haeppycomplements.haeppytreegrid import ProgressStyle


def test_progress(grid):
    with pytest.raises(ValueError):
        ProgressStyle(maximum=0)
    grid.set_progress_style("amount",ProgressStyle(minimum=-10,maximum=10,show_value=False))
    grid.show()
    grid.grab()
    assert grid.summary_value("amount") == "17"
    grid.set_progress_style("amount",None)
