from copy import copy
from openpyxl.formatting.rule import DataBarRule
from ..powergrid.features.excel_styles import literal, paint


def detail(sheet, cell, item, data, snap, is_tree):
    t = snap.tokens
    bg = ("#edf4ff" if not item.depth else "#f5f8fc") if item.branch else t["input_bg"]
    literal(cell, data.value)
    if data.fmt:
        cell.number_format = data.fmt
    paint(cell,t,bg,snap.text,data.align,item.branch,data.style,"#e4ebf4",10.5)
    if is_tree:
        align = copy(cell.alignment)
        align.indent = min(item.depth, 250)
        cell.alignment = align
    bar = data.bar
    if bar:
        color = data.style.foreground if data.style and bar.use_conditional_color else None
        from ..powergrid.features.excel_styles import rgb
        sheet.conditional_formatting.add(cell.coordinate,DataBarRule(
            start_type="num", start_value=bar.minimum/data.scale, end_type="num",
            end_value=bar.maximum/data.scale, color=rgb(color or bar.color).lower(), showValue=bar.show_value))


def summary(cell, data, tokens):
    literal(cell, data.value)
    if data.fmt:
        cell.number_format = data.fmt
    paint(cell,tokens,tokens["summary_bg"],tokens["muted"],data.align,True)
