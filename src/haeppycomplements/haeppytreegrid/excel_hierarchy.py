"""Tree traversal in the current sibling order."""
def export_nodes(grid, scope):
    if scope == "leaves":
        return grid.filtered_leaves()
    if scope == "visible":
        return grid.visible_nodes()
    return list(grid._walk(False))


def outline(sheet, row, item, cfg):
    dim = sheet.row_dimensions[row]
    if cfg.scope == "tree":
        dim.outlineLevel = min(item.depth, 7)
        dim.hidden = cfg.preserve_expansion and item.hidden
        dim.collapsed = cfg.preserve_expansion and item.collapsed


def leaf_rows(rows, start):
    # Only terminal records may contribute to a subtotal or the final summary.
    groups = {None: []}
    for i,item in enumerate(rows, start):
        if not item.branch:
            groups[None].append(i)
            for parent in item.parents:
                groups.setdefault(parent, []).append(i)
    return groups
