"""Plan visible detail ranges once. Never aggregate subtotal cells twice."""
from openpyxl.cell import WriteOnlyCell
from openpyxl.utils import get_column_letter
from PySide6.QtGui import QColor
from .summaries import raw_summary, format_summary
from .excel_styles import paint, literal


def layout(snap, start):
    groups = snap.groups
    rows = []
    ranges = []
    spans = {}
    source = groups.flatten() if groups else (("data", i) for i in snap.ids)
    for kind, key in source:
        if kind == "footer" and not snap.config.include_subtotals:
            continue
        n = start + len(rows)
        rows.append((kind, key))
        if kind == "data":
            if ranges and ranges[-1][1] == n-1:
                ranges[-1][1] = n
            else:
                ranges.append([n, n])
        elif kind == "header":
            spans[key] = []
    if groups:
        for part in ranges:
            path = groups.row_paths[rows[part[0]-start][1]]
            for depth in range(1, len(path)+1):
                spans[path[:depth]].append(part)
    if snap.summary or snap.calculations:
        rows.append(("summary", ()))
    return rows, ranges, spans


def aggregate(ws, snap, row, kind, path, ranges, spans):
    t, engine = snap.tokens, snap.groups
    grand = kind == "summary"
    style = None
    if grand:
        ops, ids = snap.summary, snap.ids
        values = {}
        for key, op in ops.items():
            if op:
                j = snap._key_index[key]
                values[key] = raw_summary(op, snap.columns[j], snap.model.cache(j), ids)
        for key, calculation in snap.calculations.items():
            values[key] = calculation.evaluate(values.get)
        bg, fg = t["summary_bg"], t["muted"]
        title = "Total general"
        parts = ranges
    else:
        depth = len(path)-1
        style = engine.style(depth)
        dark = QColor(t["surface"]).lightness() < 128
        bg = style.background or (t["header_bg"] if dark else "#f2f5fa" if depth else "#edf4ff")
        fg = style.foreground or (t["text"] if dark else "#153768")
        ids = engine.members[path]
        ops = engine.option(depth, "subtotals")
        title = ("Subtotal " if kind == "footer" else "") + engine.titles[path]
        position = engine.option(depth, "subtotal_position")
        show = snap.config.include_subtotals and engine.option(depth, "show_subtotals")
        values = engine.nodes[path].subtotals if show and (kind == "footer" or position != "footer") else {}
        # Ranges are ordered by the actual outline, including collapsed siblings.
        parts = spans[path]
    complete = sum(b-a+1 for a,b in parts) == len(ids) and 0 < len(parts) <= 250
    label = next((k for k in snap.keys if k not in values), None)
    output = []
    for i, key in enumerate(snap.keys, 1):
        cell = WriteOnlyCell(ws) if ws.parent.write_only else ws.cell(row, i)
        output.append(cell)
        j = snap._key_index[key]
        col = snap.columns[j]
        fmt = None if grand else snap.conditional.resolve(snap.model, path, j, values)
        color = style.subtotal_color if style and key in values else None
        paint(cell,t,bg,color or fg,"right" if key in values else "left",
              style.bold if style else True,fmt,style.border_color if style else None,
              style.font_size*.75 if style else None)
        if key == label:
            literal(cell,title)
        elif grand and key in snap.calculations:
            calculation = snap.calculations[key]
            if snap.config.value_mode == "display":
                literal(cell, calculation.display(values[key]))
            else:
                literal(cell, values[key])
                if snap.config.value_mode == "typed":
                    cell.number_format = calculation.excel_format()
        elif key in values:
            op = ops[key]
            if snap.config.value_mode == "display":
                literal(cell, format_summary(op, col, values[key]))
                continue
            literal(cell, values[key])
            if snap.config.value_mode == "raw":
                continue
            if col.type == "number" and op not in ("count","distinct"):
                cell.number_format = col.effective_format or "General"
            if complete and isinstance(op,str) and values[key] is not None:
                func = {"sum":"SUM","avg":"AVERAGE","min":"MIN","max":"MAX"}.get(op)
                if func and col.type == "number":
                    name = get_column_letter(i)
                    refs = ",".join(f"{name}{a}:{name}{b}" for a,b in parts)
                    cell.value = f"={func}({refs})"

    if ws.parent.write_only:
        ws.append(output)
