from ..haeppytree.nodes import descendants


def protected(grid,parent,protect_edits=True):
    if any(id is None for id,key in grid._errors):
        return True
    ids = {n.id for n in descendants(parent)} if parent else set(grid.model.nodes)
    if protect_edits and (grid._changed_ids() & ids or grid._invalid_ids() & ids):
        return True
    return any({m.node_id,m.old_parent_id,m.new_parent_id} & ids for m in grid.get_moves())
