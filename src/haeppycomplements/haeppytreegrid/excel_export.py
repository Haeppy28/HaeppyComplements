"""Build the workbook solely from the captured view."""
from io import BytesIO
from openpyxl import Workbook
from ..powergrid.features.excel_headers import headers
from ..powergrid.features.excel_styles import literal, paint
from .excel_styles import detail, summary
from .excel_formulas import formula
from .excel_hierarchy import outline, leaf_rows


def render(snap, check, progress, warning):
    streaming = snap.config.data_source=="provider"
    book = Workbook(write_only=streaming)
    sheet = book.create_sheet() if streaming else book.active

    def new_cell(row,col):
        if not streaming:
            return sheet.cell(row,col)
        from openpyxl.cell import WriteOnlyCell
        cell = WriteOnlyCell(sheet)
        cell.row,cell.column = row,col
        current[col-1] = cell
        return cell
    cfg = snap.config
    sheet.title = cfg.sheet_name
    sheet.sheet_view.showGridLines = False
    sheet.sheet_properties.outlinePr.summaryBelow = False
    total = len(snap.rows)
    warned = set()

    def warn(message):
        if message not in warned:
            warned.add(message)
            warning(message)

    if len(snap.keys)>16384:
        raise ValueError("Demasiadas columnas para Excel")
    start = headers(sheet,snap)
    if start+total+bool(snap.summary)-1 > 1048576:
        raise ValueError("Demasiadas filas para Excel")
    groups = leaf_rows(snap.rows,start) if cfg.include_formulas else {}

    def aggregate(cell, op, parent):
        if cfg.include_formulas and op:
            kind = snap.types[cell.column-snap.depth-1]
            if cell.value is None or (op in ("min", "max") and kind not in ("number","date","datetime")):
                warn("Se conservaron valores sin equivalente numérico en Excel.")
                return
            expr = formula(op,cell.column,groups.get(parent,[]),snap.expected[parent],cfg.value_mode,warn)
            if expr:
                cell.value = expr

    progress(0,total)
    for i,item in enumerate(snap.rows,1):
        current = [None]*len(snap.keys)
        check()
        row = start+i-1
        outline(sheet,row,item,cfg)
        sheet.row_dimensions[row].height = snap.height*.75
        if item.depth>7 and cfg.scope=="tree":
            warn("Excel admite siete niveles de agrupación. Se mantiene la sangría adicional.")
        for j,title in enumerate(item.path,1):
            cell = new_cell(row,j)
            literal(cell,title)
            paint(cell,snap.tokens,snap.tokens["input_bg"],snap.text)
        for j,data in enumerate(item.cells):
            cell = new_cell(row,snap.depth+j+1)
            detail(sheet,cell,item,data,snap,j==0)
            if item.branch:
                aggregate(cell,snap.ops[j],item.id)
        if streaming:
            sheet.append(current)
        if i%cfg.block_size==0 or i==total:
            progress(i,total)
    if snap.summary:
        if streaming and snap.calculations:
            totals = snap.rows.total.result()
            for key, data in zip(snap.rows.keys, snap.summary):
                calc = snap.calculations.get(key)
                if calc:
                    value = calc.evaluate(totals.get)
                    data.value = calc.display(value) if cfg.value_mode == "display" else value
        current = [None]*len(snap.keys)
        row = start+total
        sheet.row_dimensions[row].height = 26
        for j,data in enumerate(snap.summary,snap.depth+1):
            cell = new_cell(row,j)
            summary(cell,data,snap.tokens)
            aggregate(cell,data.op,None)
        if streaming:
            sheet.append(current)
    check()
    out = BytesIO()
    book.save(out)
    book.close()
    check()
    return out.getvalue()
