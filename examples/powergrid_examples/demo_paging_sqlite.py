"""SQLite en memoria. Claves y operadores permitidos, valores parametrizados."""
import sqlite3
from PySide6.QtWidgets import QApplication
from haeppycomplements.powergrid import ColumnDef, PageError, PageResult, PagingConfig, PowerGrid

FIELDS = {"code": "code", "region": "region"}
OPS = {"eq": "=", "ne": "<>", "gt": ">", "ge": ">=", "lt": "<", "le": "<="}


def where(filters):
    parts, args = [], []
    for f in filters:
        key = FIELDS[f.column]
        if f.values is not None:
            marks = ",".join("?" for _ in f.values)
            parts.append(f"{key} IN ({marks})" if marks else "0")
            args.extend(f.values)
        if not f.text:
            continue
        if f.operator in OPS:
            parts.append(f"{key} COLLATE NOCASE {OPS[f.operator]} ?")
            args.append(f.text)
        elif f.operator == "between":
            low, high = f.text.split(";", 1)
            parts.append(f"{key} COLLATE NOCASE BETWEEN ? AND ?")
            args.extend([low.strip(), high.strip()])
        else:
            op = f.operator.removeprefix("not_")
            pattern = f.text.replace("!", "!!").replace("%", "!%").replace("_", "!_")
            if op in ("contains", "ends"):
                pattern = "%" + pattern
            if op in ("contains", "starts"):
                pattern += "%"
            negate = "NOT " if f.operator.startswith("not_") else ""
            parts.append(f"{key} {negate}LIKE ? ESCAPE '!'")
            args.append(pattern)
    return (" WHERE " + " AND ".join(parts) if parts else ""), args


def demo():
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE sales(code TEXT PRIMARY KEY, region TEXT)")
    db.executemany("INSERT INTO sales VALUES (?, ?)",
                   ((f"A-{n:05}", ("Sur", "Norte", "Centro")[n % 3]) for n in range(5000)))
    grid = PowerGrid([ColumnDef("code", "Código", is_key=True, width=250),
                      ColumnDef("region", "Regional", stretch=True)],
                     paging=PagingConfig(mode="paged", source="external", page_size=25))
    grid.destroyed.connect(lambda *_: db.close())

    def respond(req):
        try:
            clause, params = where(req.filters)
            if req.filter_column:
                field = FIELDS[req.filter_column]
                values = db.execute(f"SELECT DISTINCT {field} FROM sales{clause} ORDER BY 1", params)
                grid.set_filter_values(req.request_id, [v[0] for v in values])
                return
            order = "code"
            if req.sort:
                direction = "DESC" if req.sort.order == "desc" else "ASC"
                order = f"{FIELDS[req.sort.column]} {direction}, code"
            total = db.execute("SELECT COUNT(*) FROM sales" + clause, params).fetchone()[0]
            rows = db.execute(f"SELECT code, region FROM sales{clause} ORDER BY {order} LIMIT ? OFFSET ?",
                              params + [req.limit, req.offset]).fetchall()
            grid.set_page_result(PageResult(req.request_id, rows, total))
        except (sqlite3.Error, ValueError, KeyError) as exc:
            grid.set_page_error(PageError(req.request_id, str(exc)))

    grid.pageRequested.connect(respond)
    grid.filterValuesRequested.connect(respond)
    grid.resize(850, 520)
    grid.setWindowTitle("Consulta paginada · SQLite")
    grid.reload_data()
    return grid


if __name__ == "__main__":
    app = QApplication([])
    window = demo()
    window.show()
    app.exec()
