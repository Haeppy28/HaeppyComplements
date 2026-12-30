from PySide6.QtWidgets import QApplication


def copy_visible(grid):
    cols = [grid._index[k] for k in grid.visual_order() if grid.column_visible(k)]
    lines = ["\t".join(grid._columns[c].title for c in cols)]
    for node in grid.visible_nodes():
        index = grid.model.at(node)
        cells = [index.siblingAtColumn(c).data() or "" for c in cols]
        lines.append("    "*(len(grid.get_path(node.id))-1)+"\t".join(cells))
    QApplication.clipboard().setText("\n".join(lines))
