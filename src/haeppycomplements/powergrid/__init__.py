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

from .core.column_def import ColumnDef
from .ui.table_view import PowerGrid, PowerTableView

__version__ = "2.0.0"

__all__ = ["PowerGrid", "PowerTableView", "ColumnDef", "__version__"]
