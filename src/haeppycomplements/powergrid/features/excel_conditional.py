"""Keep simple comparisons live. Resolve complex combinations through PG-02."""
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from .excel_styles import rgb

OPS = dict(lt="lessThan", le="lessThanOrEqual", gt="greaterThan",
           ge="greaterThanOrEqual", eq="equal", ne="notEqual", between="between")


def add_rules(ws, snap, ranges):
    native = set()
    if not ranges or snap.config.value_mode != "typed":
        return native
    for i, key in enumerate(snap.keys, 1):
        col = snap._key_index[key]
        rules = [r for r in snap.conditional.by_column.get(col, ()) if r.enabled]
        if len(rules) != 1 or snap.columns[col].type != "number":
            continue
        rule = rules[0]
        if rule.target != "cell" or rule.compare_column or rule.operator not in OPS:
            continue
        values = rule.value if rule.operator == "between" else [rule.value]
        if not all(type(v) in (int, float) for v in values):
            continue
        style = rule.style
        font = Font(color=rgb(style.foreground) if style.foreground else None,
                    bold=style.bold, italic=style.italic, strike=style.strikeout,
                    underline="single" if style.underline else None)
        fill = PatternFill("solid", fgColor=rgb(style.background)) if style.background else None
        native.add(col)
        letter = get_column_letter(i)
        address = " ".join(f"{letter}{a}:{letter}{b}" for a,b in ranges)
        ws.conditional_formatting.add(address, CellIsRule(operator=OPS[rule.operator],
            formula=list(map(str, values)), font=font, fill=fill))

    return native
