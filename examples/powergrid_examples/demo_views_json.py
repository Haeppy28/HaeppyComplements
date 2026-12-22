"""Persistencia externa. Guarda una vista en la carpeta local del ejemplo."""
from pathlib import Path

from PySide6.QtCore import QStandardPaths
from PySide6.QtWidgets import QApplication, QLabel, QPushButton, QVBoxLayout, QWidget

from haeppycomplements.powergrid import ColumnDef, PowerGrid


def demo(path):
    window = QWidget()
    window.setWindowTitle("PowerGrid · Vista JSON")
    layout = QVBoxLayout(window)
    grid = PowerGrid([ColumnDef("name", "Asesor", width=180),
                      ColumnDef("region", "Regional", stretch=True)],
                     [["José", "Sur"], ["Ana", "Norte"]])
    layout.addWidget(grid)
    status = QLabel("Filtra u ordena, guarda y vuelve a abrir el ejemplo.")
    status.setWordWrap(True)
    layout.addWidget(status)
    save = QPushButton("Guardar configuración")
    layout.addWidget(save)

    def save_file():
        # La aplicación escribe primero y registra la vista tras el éxito.
        try:
            draft = grid.create_view("Mi vista", default=True) if not grid.get_views() else grid.get_views()[0]
            draft["id"] = 1
            draft["state"] = grid.save_state(include_filters=True)
            payload = grid.view_to_json(draft)
            path.parent.mkdir(parents=True, exist_ok=True)
            temp = path.with_suffix(".tmp")
            temp.write_text(payload, encoding="utf-8")
            temp.replace(path)
            grid.set_views([draft])
            grid.apply_default_view()
            status.setText(f"Vista guardada en {path}")
        except (OSError, ValueError, TypeError) as exc:
            status.setText(f"No se pudo guardar la vista. {exc}")

    save.clicked.connect(save_file)
    if path.exists():
        try:
            view = grid.view_from_json(path.read_text(encoding="utf-8"))
            grid.set_views([view])
            grid.apply_default_view()
            status.setText(f"Vista recuperada de {path}")
        except (OSError, ValueError, TypeError) as exc:
            status.setText(f"No se pudo recuperar la vista. {exc}")
            save.setEnabled(False)
    window.resize(600, 350)
    return window


if __name__ == "__main__":
    app = QApplication([])
    app.setApplicationName("HaeppyViewsExample")
    root = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation)
    window = demo(Path(root) / "vista.json")
    window.show()
    app.exec()
