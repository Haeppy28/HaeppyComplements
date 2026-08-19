"""Configuracion compartida de los tests de HaeppyComplements.

Define la instancia de QApplication (offscreen) y neutraliza los dialogos
modales para que la bateria corra sin interaccion (local y CI).
"""
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication, QMessageBox

QMessageBox.information = staticmethod(lambda *a, **k: QMessageBox.StandardButton.Ok)
QMessageBox.warning = staticmethod(lambda *a, **k: QMessageBox.StandardButton.Ok)
QMessageBox.critical = staticmethod(lambda *a, **k: QMessageBox.StandardButton.Ok)
QMessageBox.about = staticmethod(lambda *a, **k: None)


@pytest.fixture(scope="session")
def qapp():
    """Instancia de QApplication compartida por toda la sesion."""
    app = QApplication.instance() or QApplication(sys.argv)
    yield app
