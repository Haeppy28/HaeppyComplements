"""Proveedor simulado para practicar filtros, valores y respuestas asíncronas."""
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
from haeppycomplements.powergrid import ColumnDef, PagingConfig, PageResult, PowerGrid


def demo(mode="paged", cache=None, editable=False):
    columns = [ColumnDef("id", "Código", is_key=True),
               ColumnDef("name", "Asesor", stretch=True, editable=True, required=True),
               ColumnDef("region", "Regional", width=160)]
    grid = PowerGrid(columns, editable=editable, track_changes=editable,
                     paging=PagingConfig(mode=mode, source="external", cache=cache,
                                         page_size=10, auto_load=True))
    # Esta tabla representa un servidor en memoria únicamente para la demostración.
    source = PowerGrid(columns, [[i, f"Asesor {i}", ("Sur", "Norte", "Centro")[i % 3]]
                                 for i in range(1, 248)], parent=grid)
    source.hide()

    def respond(req):
        with source.proxy.batch_refresh():
            source.clear_filters()
            for f in req.filters:
                source.set_filter(f.column, f.operator, f.text)
                if f.values is not None:
                    source.proxy.set_value_filter(source.column_keys().index(f.column), f.values)
            if req.sort:
                source.sort_by(req.sort.column, req.sort.order)
            else:
                source.sort_by("", None)
        if req.filter_column:
            col = source.column_keys().index(req.filter_column)
            grid.set_filter_values(req.request_id, source._value_filter_values(col))
            return
        records = source.visible_rows()
        grid.set_page_result(PageResult(req.request_id, records[req.offset:req.offset + req.limit],
                                        len(records)))

    def request(req):
        QTimer.singleShot(250, grid, lambda: respond(req))

    grid.pageRequested.connect(request)
    grid.filterValuesRequested.connect(request)
    grid.resize(860, 500)
    grid.setWindowTitle("Proveedor externo simulado")
    return grid


if __name__ == "__main__":
    app = QApplication([])
    window = demo()
    window.show()
    app.exec()
