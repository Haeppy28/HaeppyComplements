"""Build merged bands from the same spans as the Qt header."""
from openpyxl.cell import WriteOnlyCell
from openpyxl.utils import get_column_letter
from .excel_styles import paint, literal


def headers(ws, snap):
    t = snap.tokens
    engine = snap.headers
    columns = [(key, i < snap.frozen, i+1, i+2) for i, key in enumerate(snap.keys)]
    bands = list(engine.bands()) if engine else []
    frozen = snap.frozen if snap.config.freeze_columns else 0
    freeze_row = len(bands)+2 if snap.config.freeze_headers else 1
    ws.freeze_panes = f"{get_column_letter(frozen+1)}{freeze_row}"
    for i, width in enumerate(snap.widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = max(8, min(255, width/7))
    for row, (_, height) in enumerate(bands, 1):
        ws.row_dimensions[row].height = height * .75
    for row, (level, _) in enumerate(bands, 1):
        cells = [None] * len(columns)
        for key, _, start, end in engine.spans(columns, level):
            style = engine.styles[key]
            name = "band_top" if level == 1 else "band_sub"
            bg = t[name + ("_alt" if engine.colors[key][1] else "_bg")]
            if end > start + 1:
                ref = f"{get_column_letter(start)}{row}:{get_column_letter(end-1)}{row}"
                ws.merged_cells.add(ref)
            cell = WriteOnlyCell(ws)
            literal(cell, engine.groups[key].title)
            paint(cell, t, bg, t[name+"_text"], style.alignment or "center", True,
                  style, style.bottom_border, (style.font_size or 14)*.75)
            cells[start-1] = cell
        ws.append(cells)
    cells = []
    for key in snap.keys:
        cell = WriteOnlyCell(ws)
        literal(cell, snap.columns[snap._key_index[key]].title)
        paint(cell, t, t["header_bg"], t["header_text"], bold=True)
        cells.append(cell)
    ws.append(cells)
    return len(bands)+2
