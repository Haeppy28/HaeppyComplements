"""Performance: 20,000 rows x 5 columns (text, number, date, badge, text)."""
import datetime as dt
import random
import statistics
import time

from haeppycomplements.powergrid import ColumnDef, PowerGrid

N = 20000
SET_ROWS_LIMIT_S = 1.5
FILTER_LIMIT_MS = 50.0

_NAMES = ["Juan Pérez", "Laura Rodríguez", "Carlos Martínez", "Ana García",
          "Martín López", "Sofía Castro", "Andrés Gómez", "Valentina Ruiz"]
_STATES = ["Activo", "Bloqueado", "Inactivo", "Cambio pendiente"]


def _rows():
    rnd = random.Random(7)
    start = dt.date(2024, 1, 1)
    return [{
        "code": f"DOC-{i:06d}",
        "amount": round(rnd.uniform(0, 100000), 2),
        "when": start + dt.timedelta(days=rnd.randrange(0, 1100)),
        "state": rnd.choice(_STATES),
        "name": f"{rnd.choice(_NAMES)} {i}",
    } for i in range(N)]


def _columns():
    return [
        ColumnDef("code", "Código", is_key=True),
        ColumnDef("amount", "Valor", type="number"),
        ColumnDef("when", "Fecha", type="date"),
        ColumnDef("state", "Estado", type="badge",
                  badges={"Activo": "success", "Bloqueado": "warning",
                          "Inactivo": "muted", "Cambio pendiente": "info"}),
        ColumnDef("name", "Nombre"),
    ]


def test_20000_rows_set_rows_and_filters(qapp):
    rows = _rows()
    g = PowerGrid(_columns(), summary=True)
    g.resize(900, 500)
    g.show()
    g.set_summary("amount", "sum")

    t0 = time.perf_counter()
    g.set_rows(rows)
    set_rows_s = time.perf_counter() - t0
    assert g.row_count() == N and g.visible_row_count() == N

    results = {}
    for label, key, op, text in (
            ("contains (text)", "name", "contains", "martin 1"),
            ("ge (number)", "amount", "ge", "50.000,50"),
            ("between (date)", "when", "between", "2025; 2026")):
        samples = []
        for _ in range(5):
            t0 = time.perf_counter()
            g.set_filter(key, op, text)
            samples.append((time.perf_counter() - t0) * 1000.0)
            g.set_filter(key, op, "")
        results[label] = (statistics.median(samples), samples)
        assert g.visible_row_count() == N

    # sanity of the results themselves
    g.set_filter("when", "between", "2025; 2026")
    assert 0 < g.visible_row_count() < N
    g.set_filter("when", "between", "")
    g.set_filter("amount", "ge", "50.000,50")
    assert all(r["amount"] >= 50000.5 for r in g.visible_rows())
    g.set_filter("amount", "ge", "")

    t0 = time.perf_counter()
    g.sort_by("amount", "desc")
    sort_ms = (time.perf_counter() - t0) * 1000.0
    assert g.visible_rows()[0]["amount"] == max(r["amount"] for r in rows)

    print(f"\n[PERF] set_rows({N} rows x 5 cols): {set_rows_s * 1000:.0f} ms")
    for label, (median, samples) in results.items():
        print(f"[PERF] set_filter {label}: median {median:.1f} ms "
              f"(runs: {', '.join(f'{s:.1f}' for s in samples)})")
    print(f"[PERF] sort_by amount desc: {sort_ms:.1f} ms")

    assert set_rows_s < SET_ROWS_LIMIT_S
    for label, (median, _samples) in results.items():
        assert median < FILTER_LIMIT_MS, f"{label}: {median:.1f} ms"
