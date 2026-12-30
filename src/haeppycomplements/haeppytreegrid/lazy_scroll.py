from PySide6.QtCore import QPoint, QTimer


def near_end(grid):
    cfg = grid._lazy.cfg
    if not cfg.enabled or not cfg.auto_load or grid._lazy.applying or grid._restoring:
        return
    view = grid.view
    rect = view.viewport().rect()
    idx = view.indexAt(QPoint(2,rect.bottom()-1))
    if not idx.isValid():
        return
    seen = set()
    while idx.isValid() and view.visualRect(idx).bottom()>=0:
        n = idx.internalPointer()
        parent = grid.model.parents[n]
        if parent not in seen:
            seen.add(parent)
            key = parent.id if parent else None
            if key in grid._lazy.branches:
                info = grid.branch_info(key)
                if info.has_more and info.state.value=="partial" and info.loaded-grid.model.rows[n]-1<=cfg.prefetch_threshold:
                    QTimer.singleShot(0,grid,lambda k=key:grid.load_more(k) if k in grid._lazy.branches else None)
                    return
        idx = view.indexAbove(idx)
