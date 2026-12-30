from dataclasses import dataclass


@dataclass(frozen=True)
class NodeMove:
    node_id: str
    old_parent_id: str
    old_position: int
    new_parent_id: str
    new_position: int
