"""Resolve Qt model data, callbacks and styles on the GUI thread."""
from collections import Counter
from types import SimpleNamespace as Record
from ..powergrid.features.excel_export import _cell_value
from ..powergrid.features.summaries import BAR_LABELS, raw_summary
from ..powergrid.core.theme import load_style
from ..powergrid.core.header_engine import HeaderEngine
from .excel_hierarchy import export_nodes


def capture(grid, cfg):
    if grid._pending:
        grid._timer.stop()
        grid._apply_pending()
    m = grid.model
    keys = [k for k in grid.visual_order() if grid.column_visible(k)]
    remote = cfg.data_source=="provider"
    if remote and (grid.has_changes() or grid.has_moves() or grid.has_errors()):
        raise ValueError("Resuelve los cambios o errores pendientes antes de exportar")
    nodes = [] if remote else export_nodes(grid, cfg.scope)
    paths = [grid.get_path(n.id)[:-1] for n in nodes]
    depth = max(map(len, paths), default=0) if cfg.scope=="leaves" and cfg.include_path else 0
    titles = [cfg.path_headers[i] if i < len(cfg.path_headers) else f"Nivel {i+1}" for i in range(depth)]
    extra = [object() for _ in titles]
    columns = [Record(title=t) for t in titles] + [Record(title=grid.column_def(k).title) for k in keys]
    header = grid.get_header_config() if cfg.include_multilevel_headers else None
    expected = Counter()
    expected[None] = len(grid._scope_rows)
    for pos in grid._scope_rows:
        parent = m.parents[m.records[pos]]
        while parent:
            expected[parent.id] += 1
            parent = m.parents[parent]
    rows = []
    sources = {False:Record(model=m.values,config=cfg), True:Record(model=m.branches,config=cfg)}
    for node, parents in zip(nodes,paths):
        cells = []
        idx = m.branch_rows[node] if node.branch else m.positions[node]
        for key in keys:
            col = grid._index[key]
            cdef = grid.column_def(key)
            style = None
            if cfg.include_conditional_formatting:
                style = grid._conditional.resolve(*grid._rule_args(node,col))
            value, fmt, align = _cell_value(sources[node.branch], idx, col, cdef)
            if col == 0:
                value = node.text
            elif node.branch and grid._aggregations.get(key) in ("count","distinct"):
                value = m.cell(node,col)
                if cfg.value_mode == "display":
                    value = str(value)
                fmt = None
            bar = grid._progress.get(col) if cfg.include_progress_bars and cfg.value_mode!="display" else None
            value, fmt, scale = grid._excel_value(key, value, fmt, cfg)
            cells.append(Record(value=value, fmt=fmt, align=align, style=style, bar=bar, scale=scale))
        rows.append(Record(id=node.id, branch=node.branch, parents=[p.id for p in parents],
            depth=0 if cfg.scope=="leaves" else len(parents), hidden=any(not p.expanded for p in parents),
            collapsed=node.branch and not node.expanded, cells=cells,
            path=[p.text for p in parents] if depth else []))
    summary = []
    summary_rows = grid._scope_rows
    if grid._calculations and cfg.scope == "visible":
        summary_rows = [m.positions[n] for n in nodes if not n.branch]
    def operand(key):
        op = grid.summary_op(key)
        if not op:
            return None
        if grid.summary_scope().value == "provider":
            return grid.provider_totals().get(key)
        return raw_summary(op, grid.column_def(key), m.values.cache(grid._index[key]), summary_rows)

    if cfg.include_summary and grid.summary_visible():
        for key in keys:
            op = grid.summary_op(key)
            cdef = grid.column_def(key)
            value = fmt = None
            calculation = grid.summary_calculation(key)
            if calculation:
                value = calculation.evaluate(operand)
                if cfg.value_mode == "display":
                    value = calculation.display(value)
                elif cfg.value_mode == "typed":
                    fmt = calculation.excel_format()
            elif op:
                value = operand(key)
                if grid.summary_scope().value=="provider":
                    value = grid.provider_totals().get(key)
                if cfg.value_mode=="display":
                    value = BAR_LABELS[op]+" "+grid.summary_value(key)
                elif cfg.value_mode=="typed":
                    fmt = '"'+BAR_LABELS[op]+' "#,##0'
                    if op not in ("count","distinct"):
                        value, _, _ = grid._excel_value(key,value,None,cfg)
            summary.append(Record(value=value, fmt=fmt, op=op, align=cdef.effective_alignment))
    snap = Record(config=cfg, tokens=grid.tokens() if cfg.use_theme else dict(load_style("light")[1]),
        headers=HeaderEngine(header,grid.column_keys()) if header else None,
        columns=columns, keys=extra+keys, _key_index={k:i for i,k in enumerate(extra+keys)},
        widths=[150]*depth+[grid.column_width(k) for k in keys], frozen=grid.frozen_count()+depth,
        depth=depth, rows=rows, summary=summary, expected=expected, calculations=dict(grid._calculations),
        ops=[("custom" if callable(grid._aggregations.get(k)) else grid._aggregations.get(k)) for k in keys],
        types=[grid.column_def(k).type for k in keys],
        text=grid.theme.text if cfg.use_theme else "#193453", height=grid.theme.row_height)
    if remote:
        from .excel_provider import prepare
        prepare(grid,snap)
    return snap
