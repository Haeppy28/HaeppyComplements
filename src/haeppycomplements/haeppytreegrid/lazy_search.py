def remote_targets(grid, manager):
    # A managed root represents a provider-owned forest. Otherwise each
    # top-level branch is a stable anchor for its own result paths.
    if None in manager.branches or not grid.model.roots:
        return [None]
    return [n.id for n in grid.model.roots if n.branch]


def remote_choices(grid,col):
    return grid._lazy.choices.get(grid._columns[col].key)
