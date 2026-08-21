"""PowerGrid - Tabla avanzada con filtros, resumenes y edicion inline.

Componente de HaeppyComplements. Uso recomendado:

    from haeppycomplements.powergrid import PowerGrid, ColumnDef

    grid = PowerGrid(columns=[...], data=[...])
"""

from .core.column_def import ColumnDef
from .ui.table_view import PowerTableView

__version__ = "1.0.0"


def setup_table(
    columns=None,
    headers=None,
    data=None,
    parent=None,
    pos=(0, 0),
    anchor="parent",
    margins=(0, 0, 0, 0),
    # Filtros
    filters=True,
    filters_position="top",
    filter_type="both",
    filter_visible=True,
    filter_style=None,
    filter_modes=None,
    multi_filter_separator=";",
    # Resumenes
    summaries=None,
    summaries_position="bottom",
    summary_style=None,
    # Columnas
    stretch_last_section=True,
    # Personalizacion
    colors=None,
    font=None,
    header_font=None,
    row_height=6,
    header_height=6,
    zebra=True,
    grid_lines=False,
    editable=True,
    sortable=True,
    resizable=True,
    grouping=False,
    context_menu=True,
    fixed_width=None,
    fixed_height=None,
    style: str = None,
    filter_row_height: int = 26,
    edit_triggers=None,
    menu_icons=None,
    style_preset=None,
):
    """Crea y configura una PowerTableView completa.

    Args:
        columns: Lista de ColumnDef.
        headers: Lista de strings (solo si columns=None).
        data: Lista de listas con los datos.
        parent: Widget padre.
        pos: (x, y) posicion dentro del padre.
        anchor: Comportamiento de redimensionamiento.
        margins: (left, top, right, bottom) margenes.
        filters: True/False o dict con configuracion.
        filters_position: "top" o "bottom".
        filter_type: "boxes" (solo cajas), "menu" (solo contextual), "both", "none".
        filter_visible: True para mostrar filtros, False para ocultar.
        filter_style: Hoja de estilos CSS para la fila de filtros.
        multi_filter_separator: Separador para multiples criterios OR (default: ";").
        summaries: Lista de operaciones: ["sum","count","avg","min","max"].
        summaries_position: "top" o "bottom".
        summary_style: Hoja de estilos CSS para la barra de resumenes.
        colors: Dict con colores personalizados.
        style: Hoja de estilo CSS personalizada para toda la tabla.
               Si se proporciona, anula los parámetros colors, summary_style y filter_style.
               El CSS debe usar selectores descendientes que comiencen con "PowerTableView"
               para afectar solo a los subcomponentes de la tabla.
        filter_row_height: Alto de la fila de filtros en pixeles (default: 26).
        edit_triggers: Triggers de edicion (QAbstractItemView.EditTrigger).
                       None usa el default de Qt (doble clic y F2).
        menu_icons: Dict {accion: {estado: icono}} para personalizar los iconos
                    del menu del encabezado. Ver PowerGrid.ui.filter_menu para
                    el formato (str | (str, color) | None).
        style_preset: Clave del estilo default de PowerGrid: "modern_gray",
                    "modern_blue", "modern_teal", "dark_blue" o
                    "violaceo_blue" (o ruta a un .qss propio). Se puede
                    cambiar en caliente con grid.set_style_preset(...).
        row_height: Alto de fila en pixeles.
        header_height: Alto del header en pixeles.
        zebra: Colores alternados.
        grid_lines: Mostrar lineas de grid.
        editable: Permitir edicion inline.
        sortable: Permitir ordenamiento por clic.
        resizable: Permitir redimensionar columnas.
        grouping: Habilitar agrupaciones.
        context_menu: Menu contextual en datos.

    Returns:
        PowerTableView configurado.
    """
    return PowerTableView(
        columns=columns, headers=headers, data=data, parent=parent,
        pos=pos, anchor=anchor, margins=margins,
        filters=filters, filters_position=filters_position,
        filter_type=filter_type, filter_visible=filter_visible,
        filter_style=filter_style,
        filter_modes=filter_modes, multi_filter_separator=multi_filter_separator,
        summaries=summaries, summaries_position=summaries_position,
        summary_style=summary_style,
        stretch_last_section=stretch_last_section,
        colors=colors, font=font, header_font=header_font,
        row_height=row_height, header_height=header_height,
        zebra=zebra, grid_lines=grid_lines,
        editable=editable, sortable=sortable, resizable=resizable,
        grouping=grouping, context_menu=context_menu,
        fixed_width=fixed_width, fixed_height=fixed_height,
        style=style,
        filter_row_height=filter_row_height,
        edit_triggers=edit_triggers,
        menu_icons=menu_icons,
        style_preset=style_preset,
    )


# Alias ergonomico: PowerGrid es la fabrica que crea una PowerTableView.
# Habilita el import documentado:
#     from haeppycomplements.powergrid import PowerGrid
PowerGrid = setup_table

__all__ = ["setup_table", "PowerGrid", "PowerTableView", "ColumnDef"]
