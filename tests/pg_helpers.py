"""Shared helpers of the PowerGrid 2.0 tests (not collected by pytest)."""
import datetime as dt

from haeppycomplements.powergrid import ColumnDef, PowerGrid


def pump(qapp, n=5):
    """Process pending Qt events a few times (layout, timers at 0 ms)."""
    for _ in range(n):
        qapp.processEvents()


def users_columns(**overrides):
    cols = [
        ColumnDef("user", "Usuario", width=110, is_key=True, hideable=False),
        ColumnDef("name", "Nombre", width=150),
        ColumnDef("profile", "Perfil", width=130),
        ColumnDef("state", "Estado", type="badge", width=120,
                  badges={"Activo": "success", "Bloqueado": "warning",
                          "Inactivo": "muted", "Cambio pendiente": "info"}),
        ColumnDef("last", "Último ingreso", type="datetime", width=170),
    ]
    return cols


def users_rows():
    D = dt.datetime
    return [
        {"user": "mabc832", "name": "Haeppy Usuario Administrador", "profile": "Administrador",
         "state": "Activo", "last": D(2026, 12, 2, 15, 5)},
        {"user": "jperez", "name": "Juan Pérez Gómez", "profile": "Analista de nómina",
         "state": "Activo", "last": D(2026, 12, 2, 9, 12)},
        {"user": "lrodriguez", "name": "Laura Rodríguez", "profile": "Analista de nómina",
         "state": "Bloqueado", "last": D(2026, 12, 1, 18, 2)},
        {"user": "cmartinez", "name": "Carlos Martínez", "profile": "Consulta",
         "state": "Cambio pendiente", "last": None},
        {"user": "agarcia", "name": "Ana García", "profile": "Consulta",
         "state": "Inactivo", "last": D(2026, 11, 15, 16, 40)},
    ]


def users_grid(qapp=None, show=True, **kwargs):
    kwargs.setdefault("debounce_ms", 20)
    g = PowerGrid(users_columns(), users_rows(), **kwargs)
    g.resize(900, 360)
    if show:
        g.show()
        if qapp is not None:
            pump(qapp)
    return g


def values(grid, key):
    """Values of ``key`` for the visible rows (dict rows)."""
    return [r[key] for r in grid.visible_rows()]
