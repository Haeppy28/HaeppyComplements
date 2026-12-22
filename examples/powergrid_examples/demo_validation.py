"""Reglas por fila. La aplicación elige cómo mostrar los mensajes."""
from PySide6.QtWidgets import QApplication, QLabel, QVBoxLayout, QWidget
from haeppycomplements.powergrid import ColumnDef, PowerGrid


def check_amount(value, row):
    if value > row["salary"]:
        return "La deducción supera el salario."


def demo():
    window = QWidget()
    window.setWindowTitle("PowerGrid · Validación de deducciones")
    layout = QVBoxLayout(window)
    grid = PowerGrid([
        ColumnDef("name", "Asesor", is_key=True),
        ColumnDef("salary", "Salario", type="number", format="$ #,##0", width=160),
        ColumnDef("amount", "Deducción", type="number", format="$ #,##0", stretch=True,
                  editable=True, required=True, minimum=0, validator=check_amount,
                  editable_if=lambda row: row["salary"] > 0),
    ], [["Ana", 2500000, 100000], ["Juan", 0, 0]], editable=True, track_changes=True)
    layout.addWidget(grid)
    status = QLabel("Edite la deducción de Ana.")
    grid.errorsChanged.connect(lambda count: status.setText(
        " · ".join(f"{e.row_key}: {e.message}" for e in grid.get_errors()) or "Sin errores"))
    layout.addWidget(status)
    window.resize(580, 300)
    return window


if __name__ == "__main__":
    app = QApplication([])
    window = demo()
    window.show()
    app.exec()
