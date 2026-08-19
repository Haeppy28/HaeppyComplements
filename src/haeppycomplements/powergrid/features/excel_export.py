"""Exportación de la vista actual de PowerTableView a Excel (.xlsx).

Genera un archivo .xlsx (con openpyxl) que representa exactamente lo que el
usuario ve en PowerGrid: solo columnas visibles, solo filas que cumplen los
filtros actuales, tipos de dato de ColumnDef y el estilo visual de la hoja de
estilos cargada (default_style.qss o una personalizada).
"""

import os
import re
import sys
from datetime import date, datetime

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from PySide6.QtCore import QDate, QDateTime

# ----------------------------------------------------------------------------
# Fallbacks (si el QSS cargado no define el elemento)
# ----------------------------------------------------------------------------
_DEFAULT_HEADER_BG = "3B5394"
_DEFAULT_HEADER_FG = "FFFFFF"
_DEFAULT_HEADER_BORDER = "808080"
_DEFAULT_ITEM_COLOR = "1F2937"
_DEFAULT_ITEM_BORDER = "F5F5F5"
_DEFAULT_TABLE_BG = "FFFFFF"
_DEFAULT_ZEBRA_BG = "EDEDED"
_DEFAULT_FONT = "Segoe UI"
_DEFAULT_FONT_SIZE = 10

_NAMED_COLORS = {
    "white": "#ffffff", "black": "#000000", "red": "#ff0000",
    "green": "#008000", "blue": "#0000ff", "navy": "#000080",
    "gray": "#808080", "grey": "#808080", "silver": "#c0c0c0",
    "transparent": None,
}

# ----------------------------------------------------------------------------
# Parseo de QSS (el estilo actualmente cargado en PowerGrid)
# ----------------------------------------------------------------------------
def _strip_comments(qss):
    return re.sub(r"/\*.*?\*/", "", qss or "", flags=re.S)


def _qss_blocks(qss, selector):
    """Devuelve los bloques {} cuyo selector coincide exactamente con `selector`."""
    blocks = []
    for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", qss):
        for alt in m.group(1).split(","):
            if alt.strip() == selector:
                blocks.append(m.group(2))
    return blocks


def _last_block(qss, selector):
    """Último bloque del selector (la cascada QSS gana con el último)."""
    blocks = _qss_blocks(qss, selector)
    return blocks[-1] if blocks else ""


def _prop(body, prop):
    """Último valor de una propiedad dentro de un bloque {}."""
    vals = re.findall(rf"(?m)^\s*{prop}\s*:\s*([^;]+);", body)
    return vals[-1].strip() if vals else None


def _parse_color(value):
    """Convierte un color CSS (#hex, rgb(), rgba(), nombre) a RRGGBB o None."""
    if not value:
        return None
    value = value.strip().lower()
    m = re.match(r"#([0-9a-f]{6}|[0-9a-f]{3})\b", value)
    if m:
        h = m.group(1)
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        return h.upper()
    m = re.match(r"rgba?\(([^)]+)\)", value)
    if m:
        parts = [p.strip() for p in m.group(1).split(",")]
        try:
            r, g, b = int(parts[0]), int(parts[1]), int(parts[2])
            return f"{r:02X}{g:02X}{b:02X}"
        except (ValueError, IndexError):
            return None
    return _NAMED_COLORS.get(value)


def _font_family(body):
    v = _prop(body, "font-family")
    return v.strip().strip('"\'') if v else None


def _font_size(body):
    v = _prop(body, "font-size")
    if v:
        m = re.search(r"[\d.]+", v)
        if m:
            try:
                return float(m.group(0))
            except ValueError:
                pass
    return None


def _is_bold(body):
    v = _prop(body, "font-weight")
    return bool(v) and v.strip().lower() in ("bold", "bolder", "600", "700", "800", "900")


def _border_color(value):
    """Extrae el color de un valor de borde (ej: '1px solid #808080')."""
    if not value:
        return None
    m = re.search(r"#[0-9a-fA-F]{3,8}", value)
    if m:
        return _parse_color(m.group(0))
    return None

def extract_style(qss):
    """Extrae colores/fuentes del QSS para trasladarlos al Excel.

    Args:
        qss: La hoja de estilos actual de PowerGrid (table._style).

    Returns:
        Dict con los valores normalizados (colores sin '#').
    """
    qss = _strip_comments(qss)
    header = _last_block(qss, "PowerTableView QHeaderView::section")
    table = _last_block(qss, "PowerTableView QTableView")
    item = _last_block(qss, "PowerTableView QTableView::item")
    zebra = _last_block(qss, "PowerTableView QTableView::item:alternate")

    return {
        "header_bg": _parse_color(_prop(header, "background-color")) or _DEFAULT_HEADER_BG,
        "header_fg": _parse_color(_prop(header, "color")) or _DEFAULT_HEADER_FG,
        "header_bold": _is_bold(header),
        "header_font": _font_family(header) or _DEFAULT_FONT,
        "header_size": _font_size(header),
        "header_border": _border_color(_prop(header, "border-bottom")) or _DEFAULT_HEADER_BORDER,
        "item_color": _parse_color(_prop(item, "color")) or _DEFAULT_ITEM_COLOR,
        "item_border": _border_color(_prop(item, "border-bottom")) or _DEFAULT_ITEM_BORDER,
        "zebra_bg": _parse_color(_prop(zebra, "background-color")),
        "table_bg": _parse_color(_prop(table, "background-color")) or _DEFAULT_TABLE_BG,
        "font": _font_family(table) or _DEFAULT_FONT,
        "font_size": _font_size(table),
    }


# ----------------------------------------------------------------------------
# Conversión de tipos de ColumnDef a valores de Excel
# ----------------------------------------------------------------------------
_TOKEN_RE = re.compile(
    r"dddd|MMMM|yyyy|MMM|dd|MM|yy|HH|hh|mm|ss|d|M|h|s")

_TOKEN_MAP = {
    "dddd": "DDDD", "MMMM": "MMMM", "yyyy": "YYYY", "MMM": "MMM",
    "dd": "DD", "MM": "MM", "yy": "YY", "HH": "HH", "hh": "hh",
    "mm": "mm", "ss": "ss", "d": "D", "M": "M", "h": "H", "s": "S",
}


def _qt_date_format_to_excel(fmt):
    """Convierte un formato de fecha Qt (ej 'dd/MM/yyyy') a código de Excel.

    Usa una regex de alternancia (el token más largo primero) para evitar que
    los reemplazos de un carácter ("d", "h", "s") rompan tokens ya convertidos.
    """
    if not fmt:
        return None
    out = _TOKEN_RE.sub(lambda m: _TOKEN_MAP[m.group(0)], fmt)
    return out.replace("AP", "AM/PM").replace("ap", "AM/PM")


def _parse_date_value(value, fmt):
    """Parsea un valor de fecha (str) con el formato Qt de la columna.

    Returns:
        datetime.date / datetime.datetime si puede parsearlo, si no el valor
        original (se escribirá como texto).
    """
    if isinstance(value, (datetime, date)):
        return value
    if not isinstance(value, str) or not value.strip():
        return value
    fmt = fmt or "dd/MM/yyyy"
    qd = QDate.fromString(value, fmt)
    if qd.isValid():
        return qd.toPython()
    qdt = QDateTime.fromString(value, fmt)
    if qdt.isValid():
        return qdt.toPython()
    return value


def _coerce_number(value):
    """Convierte a número real (int/float) sin perder el tipo en Excel."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return value
    if isinstance(value, str):
        v = value.strip()
        if not v:
            return ""
        try:
            return float(v.replace(",", "."))
        except ValueError:
            return value
    return value


def _cell_value_and_format(raw, col_def):
    """Devuelve (valor, number_format) para una celda según el ColumnDef."""
    if col_def.type == "checkbox":
        return ("Verdadero" if raw else "Falso"), None
    if col_def.type == "number":
        return _coerce_number(raw), (col_def.format or None)
    if col_def.type == "date":
        value = _parse_date_value(raw, col_def.format)
        nf = _qt_date_format_to_excel(col_def.format or "dd/MM/yyyy")
        return value, nf
    return (raw if raw is not None else ""), None


def _alignment_for(col_def, col_type):
    """Alineación de la celda: números a la derecha, checkbox al centro."""
    if col_type == "number":
        return Alignment(horizontal="right", vertical="center")
    if col_type == "checkbox":
        return Alignment(horizontal="center", vertical="center")
    if col_def.alignment == "center":
        return Alignment(horizontal="center", vertical="center")
    if col_def.alignment == "right":
        return Alignment(horizontal="right", vertical="center")
    return Alignment(horizontal="left", vertical="center")

# ----------------------------------------------------------------------------
# Exportación principal
# ----------------------------------------------------------------------------
def export_table_to_excel(table, path):
    """Escribe la vista actual de `table` en `path` (.xlsx) con estilo.

    Solo se exportan las columnas visibles y las filas que cumplen los filtros
    actuales (el orden visible también se respeta). Los tipos de dato y el
    estilo visual provienen de ColumnDef y de la hoja de estilos cargada.

    Args:
        table: PowerTableView.
        path: Ruta destino (.xlsx).

    Returns:
        La ruta del archivo generado.
    """
    model = table._model
    header = table._header
    proxy = table._proxy

    visible_cols = [c for c in range(model.columnCount())
                    if not header.isSectionHidden(c)]
    src_rows = [proxy.mapToSource(proxy.index(r, 0)).row()
                for r in range(proxy.rowCount())]

    style = extract_style(getattr(table, "_style", None) or "")

    wb = Workbook()
    ws = wb.active
    ws.title = "Export"
    ws.sheet_view.showGridLines = False  # requisito: sin lineas de cuadricula

    # --- Fuentes, rellenos y bordes ---
    header_font = Font(
        name=style["header_font"],
        size=style["header_size"] or style["font_size"] or _DEFAULT_FONT_SIZE,
        bold=style["header_bold"],
        color=style["header_fg"])
    data_font = Font(
        name=style["font"],
        size=style["font_size"] or _DEFAULT_FONT_SIZE,
        color=style["item_color"])
    header_fill = PatternFill("solid", fgColor=style["header_bg"])
    base_fill = PatternFill("solid", fgColor=style["table_bg"])
    zebra_fill = None
    if style["zebra_bg"]:
        zebra_fill = PatternFill("solid", fgColor=style["zebra_bg"])
    zebra_enabled = getattr(table, "_zebra", True) and zebra_fill is not None

    header_border = Border(bottom=Side(style="thin", color=style["header_border"]))
    row_border = Border(bottom=Side(style="hair", color=style["item_border"]))
    header_align = Alignment(horizontal="center", vertical="center")

    # --- Cabecera (solo columnas visibles) ---
    for i, col in enumerate(visible_cols, start=1):
        cell = ws.cell(row=1, column=i, value=model.get_headers()[col])
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_align
        cell.border = header_border

    # --- Datos (solo filas visibles, valores segun ColumnDef) ---
    for r, src in enumerate(src_rows, start=2):
        zebra = zebra_enabled and (r % 2 == 1)  # Qt: fila impar de datos = zebra
        fill = zebra_fill if zebra else base_fill
        for i, col in enumerate(visible_cols, start=1):
            col_def = model.get_column(col)
            raw = model.get_raw_value(src, col)
            value, number_format = _cell_value_and_format(raw, col_def)
            cell = ws.cell(row=r, column=i, value=value)
            cell.font = data_font
            cell.fill = fill
            cell.border = row_border
            cell.alignment = _alignment_for(col_def, col_def.type)
            if number_format:
                cell.number_format = number_format

    # --- Anchos de columna (medida real del header de la tabla) ---
    for i, col in enumerate(visible_cols, start=1):
        px = header.sectionSize(col)
        ws.column_dimensions[get_column_letter(i)].width = max(8.0, min(80.0, px / 7.0))

    wb.save(path)
    return path


def open_excel_file(path):
    """Abre el archivo con la aplicación predeterminada del sistema."""
    if not path or not os.path.exists(path):
        return
    if os.name == "nt":
        os.startfile(path)  # type: ignore[attr-defined]  # Windows: abre y enfoca
    else:
        import subprocess
        if sys.platform == "darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])



