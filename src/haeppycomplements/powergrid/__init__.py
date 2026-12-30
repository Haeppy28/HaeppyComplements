"""PowerGrid 2.0 - advanced table for PySide6 (HaeppyComplements).

    from haeppycomplements.powergrid import PowerGrid, ColumnDef

    grid = PowerGrid(
        [ColumnDef("user", "Usuario", is_key=True),
         ColumnDef("state", "Estado", type="badge", badges={"Activo": "success"})],
        rows=[{"user": "jperez", "state": "Activo"}],
        summary=True,
    )

Filters live inside the header, under each title; columns can be moved and
hidden; a summary bar sits under the columns; the view state can be saved and
restored; the look is driven by theme tokens.
"""

from .core.excel_types import ExcelExportConfig
from .core.paging_types import (
    PagingConfig, PageCacheConfig, PageRequest, PageResult, PageInfo, PageError, PageFilter, PageSort,
)
from .core.header_types import HeaderConfig, HeaderGroup, HeaderStyle
from .core.group_types import GroupConfig, GroupLevel, GroupStyle, GroupInfo
from .core.view_types import PowerView, ViewId
from .core.conditional_types import ConditionalRule, ConditionalStyle
from .core.edit_types import CellChange, ValidationError
from .core.column_def import ColumnDef
from .ui.table_view import PowerGrid, PowerTableView

from .. import __version__

__all__ = ["ExcelExportConfig", "PowerGrid", "PowerTableView", "ColumnDef", "CellChange", "ValidationError",
           "PagingConfig", "PageCacheConfig", "PageRequest", "PageResult", "PageInfo",
           "PageError", "PageFilter", "PageSort",
           "HeaderConfig", "HeaderGroup", "HeaderStyle",
           "GroupConfig", "GroupLevel", "GroupStyle", "GroupInfo",
           "ConditionalRule", "ConditionalStyle", "PowerView", "ViewId", "__version__"]

from .core.summary_types import SummaryCalculation
__all__ += ["SummaryCalculation"]
