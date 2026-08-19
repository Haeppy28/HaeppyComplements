"""build_db.py - Construye nomina.db (SQLite) a partir de nomina_db.XLSX.

Uso:
    python ejemplos/example_db_sql/build_db.py

Genera la base nomina.db en el mismo directorio con las tablas:
    - documentos    (428 registros: encabezados de nomina)
    - transacciones (46.308 registros: empleados y conceptos liquidados)
"""

import datetime
import os
import sqlite3
import time

import openpyxl

BASE = os.path.dirname(os.path.abspath(__file__))
XLSX_PATH = os.path.join(BASE, "nomina_db.XLSX")
DB_PATH = os.path.join(BASE, "nomina.db")


def _fmt_date(value):
    """Convierte una fecha de Excel a texto dd/MM/yyyy (parseable por PowerGrid)."""
    if value is None:
        return None
    if isinstance(value, datetime.datetime):
        return value.strftime("%d/%m/%Y")
    if isinstance(value, datetime.date):
        return value.strftime("%d/%m/%Y")
    return str(value)


def _fmt_date_iso(value):
    """Convierte una fecha de Excel a texto ISO YYYY-MM-DD (para ORDER BY)."""
    if value is None:
        return None
    if isinstance(value, datetime.datetime):
        return value.strftime("%Y-%m-%d")
    if isinstance(value, datetime.date):
        return value.strftime("%Y-%m-%d")
    return str(value)


def _to_int(value):
    if value is None:
        return None
    try:
        return int(round(float(value)))
    except (ValueError, TypeError):
        return None


def _build_schema(conn):
    conn.executescript("""
        DROP TABLE IF EXISTS transacciones;
        DROP TABLE IF EXISTS documentos;

        CREATE TABLE documentos (
            fecha        TEXT,
            fecha_iso    TEXT,
            nmtipo       TEXT,
            nmnumero     INTEGER,
            doc_key      TEXT PRIMARY KEY,
            devengos     INTEGER,
            deducciones  INTEGER,
            neto_a_pagar INTEGER
        );

        CREATE TABLE transacciones (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            CEDULA      INTEGER,
            NOMBRE      TEXT,
            NMTIPO      TEXT,
            NMNUMERO    INTEGER,
            doc_key     TEXT,
            CPTO        TEXT,
            NOMBRECPTO  TEXT,
            CTROTRA     TEXT,
            NOMBRECTRO  TEXT,
            FECHA       TEXT,
            CANTIDAD    REAL,
            DIAS        REAL,
            DEVENGO     INTEGER,
            DEDUCCION   INTEGER,
            VALOR       INTEGER,
            TPCPTO      TEXT,
            GRUPO       TEXT,
            CARGO       TEXT,
            NOMBRECARG  TEXT,
            SUCURSAL    TEXT,
            NOMBRESUC   TEXT,
            CCOSTO      TEXT,
            NOMBRECCO   TEXT,
            DESTINO     TEXT,
            NOMBREDEST  TEXT,
            ZONA        TEXT,
            NOMBREZONA  TEXT,
            ESTADO      TEXT
        );

        CREATE INDEX idx_trx_doc    ON transacciones(doc_key);
        CREATE INDEX idx_trx_doc_ce ON transacciones(doc_key, cedula);
    """)


def _load_documentos(ws):
    """Lee la hoja documentos y devuelve filas listas para insertar."""
    rows = []
    for r in ws.iter_rows(min_row=2, values_only=True):
        if r[0] is None:
            continue
        fecha, nmtipo, nmnumero, doc_key, devengos, deducciones, neto = r[:7]
        rows.append((
            _fmt_date(fecha), _fmt_date_iso(fecha), str(nmtipo).strip(),
            _to_int(nmnumero), str(doc_key).strip(),
            _to_int(devengos), _to_int(deducciones), _to_int(neto),
        ))
    return rows


def _load_transacciones(ws):
    """Lee la hoja transacciones y devuelve filas listas para insertar."""
    rows = []
    for r in ws.iter_rows(min_row=2, values_only=True):
        if r[0] is None:
            continue
        rows.append((
            _to_int(r[0]),          # cedula
            str(r[1]).strip() if r[1] else None,   # nombre
            str(r[2]).strip() if r[2] else None,   # nmtipo
            _to_int(r[3]),          # nmnumero
            str(r[4]).strip() if r[4] else None,   # doc_key
            str(r[5]).strip() if r[5] else None,   # cp_to
            str(r[6]).strip() if r[6] else None,   # nombre_cpto
            str(r[7]).strip() if r[7] else None,   # ctrotra
            str(r[8]).strip() if r[8] else None,   # nombre_ctro
            _fmt_date(r[9]),        # fecha
            r[10] if r[10] is not None else 0.0,   # cantidad
            _to_int(r[11]),         # dias
            _to_int(r[12]),         # devengo
            _to_int(r[13]),         # deduccion
            _to_int(r[14]),         # valor
            str(r[15]).strip() if r[15] else None,  # tp_cpto
            str(r[16]).strip() if r[16] else None,  # grupo
            str(r[17]).strip() if r[17] else None,  # cargo
            str(r[18]).strip() if r[18] else None,  # nombre_cargo
            str(r[19]).strip() if r[19] else None,  # sucursal
            str(r[20]).strip() if r[20] else None,  # nombre_suc
            str(r[21]).strip() if r[21] else None,  # ccosto
            str(r[22]).strip() if r[22] else None,  # nombre_cco
            str(r[23]).strip() if r[23] else None,  # destino
            str(r[24]).strip() if r[24] else None,  # nombre_dest
            str(r[25]).strip() if r[25] else None,  # zona
            str(r[26]).strip() if r[26] else None,  # nombre_zona
            str(r[27]).strip() if r[27] else None,  # estado
        ))
    return rows


def main():
    t0 = time.perf_counter()
    wb = openpyxl.load_workbook(XLSX_PATH, read_only=True, data_only=True)
    doc_rows = _load_documentos(wb["documentos"])
    trx_rows = _load_transacciones(wb["transacciones"])
    wb.close()

    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    conn = sqlite3.connect(DB_PATH)
    try:
        _build_schema(conn)
        conn.executemany("INSERT INTO documentos VALUES (?,?,?,?,?,?,?,?)", doc_rows)
        CHUNK = 5000
        sql = ("INSERT INTO transacciones (CEDULA,NOMBRE,NMTIPO,NMNUMERO,doc_key,"
               "CPTO,NOMBRECPTO,CTROTRA,NOMBRECTRO,FECHA,CANTIDAD,DIAS,DEVENGO,"
               "DEDUCCION,VALOR,TPCPTO,GRUPO,CARGO,NOMBRECARG,SUCURSAL,NOMBRESUC,"
               "CCOSTO,NOMBRECCO,DESTINO,NOMBREDEST,ZONA,NOMBREZONA,ESTADO) "
               "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)")
        for i in range(0, len(trx_rows), CHUNK):
            conn.executemany(sql, trx_rows[i:i + CHUNK])
        conn.commit()

        c = conn.cursor()
        print("documentos   :", c.execute("SELECT COUNT(*) FROM documentos").fetchone()[0])
        print("transacciones:", c.execute("SELECT COUNT(*) FROM transacciones").fetchone()[0])
        print("empleados    :", c.execute("SELECT COUNT(DISTINCT cedula) FROM transacciones").fetchone()[0])
        print("tamano DB    :", round(os.path.getsize(DB_PATH) / 1024 / 1024, 2), "MB")
        print("tiempo       :", round(time.perf_counter() - t0, 2), "s")
    finally:
        conn.close()


if __name__ == "__main__":
    main()