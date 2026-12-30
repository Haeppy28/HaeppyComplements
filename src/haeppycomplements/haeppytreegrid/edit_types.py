"""Public snapshots use the same row_key and column fields as PowerGrid."""
from ..powergrid.core.edit_types import CellChange, ValidationError

__all__ = ["CellChange", "ValidationError"]
