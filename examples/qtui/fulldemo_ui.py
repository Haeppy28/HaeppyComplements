# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'fulldemo.ui'
##
## Created by: Qt User Interface Compiler version 6.11.1
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide6.QtCore import (QCoreApplication, QDate, QDateTime, QLocale,
    QMetaObject, QObject, QPoint, QRect,
    QSize, QTime, QUrl, Qt)
from PySide6.QtGui import (QAction, QBrush, QColor, QConicalGradient,
    QCursor, QFont, QFontDatabase, QGradient,
    QIcon, QImage, QKeySequence, QLinearGradient,
    QPainter, QPalette, QPixmap, QRadialGradient,
    QTransform)
from PySide6.QtWidgets import (QApplication, QMainWindow, QMenu, QMenuBar,
    QSizePolicy, QStatusBar, QWidget)

class Ui_MainWindow(object):
    def setupUi(self, MainWindow):
        if not MainWindow.objectName():
            MainWindow.setObjectName(u"MainWindow")
        MainWindow.resize(1219, 753)
        self.actionNueva_Fila = QAction(MainWindow)
        self.actionNueva_Fila.setObjectName(u"actionNueva_Fila")
        self.actionEliminar_Fila = QAction(MainWindow)
        self.actionEliminar_Fila.setObjectName(u"actionEliminar_Fila")
        self.actionMostrar_Ocultar_Fila_de_Filtros = QAction(MainWindow)
        self.actionMostrar_Ocultar_Fila_de_Filtros.setObjectName(u"actionMostrar_Ocultar_Fila_de_Filtros")
        self.actionPermitir_extender_detalle = QAction(MainWindow)
        self.actionPermitir_extender_detalle.setObjectName(u"actionPermitir_extender_detalle")
        self.actionCopiar_tabal_al_portapapeles = QAction(MainWindow)
        self.actionCopiar_tabal_al_portapapeles.setObjectName(u"actionCopiar_tabal_al_portapapeles")
        self.actionExportar_a_Excel = QAction(MainWindow)
        self.actionExportar_a_Excel.setObjectName(u"actionExportar_a_Excel")
        self.actiondefault_style = QAction(MainWindow)
        self.actiondefault_style.setObjectName(u"actiondefault_style")
        self.actionclassic_blue = QAction(MainWindow)
        self.actionclassic_blue.setObjectName(u"actionclassic_blue")
        self.actiondark = QAction(MainWindow)
        self.actiondark.setObjectName(u"actiondark")
        self.actionteal_green_style = QAction(MainWindow)
        self.actionteal_green_style.setObjectName(u"actionteal_green_style")
        self.actionvilaceo_blue = QAction(MainWindow)
        self.actionvilaceo_blue.setObjectName(u"actionvilaceo_blue")
        self.actionAcerca_de = QAction(MainWindow)
        self.actionAcerca_de.setObjectName(u"actionAcerca_de")
        self.centralwidget = QWidget(MainWindow)
        self.centralwidget.setObjectName(u"centralwidget")
        MainWindow.setCentralWidget(self.centralwidget)
        self.menubar = QMenuBar(MainWindow)
        self.menubar.setObjectName(u"menubar")
        self.menubar.setGeometry(QRect(0, 0, 1219, 33))
        self.menuArchivo = QMenu(self.menubar)
        self.menuArchivo.setObjectName(u"menuArchivo")
        self.menuAcciones = QMenu(self.menubar)
        self.menuAcciones.setObjectName(u"menuAcciones")
        self.menuPersonalizaci_n = QMenu(self.menubar)
        self.menuPersonalizaci_n.setObjectName(u"menuPersonalizaci_n")
        self.menuAyuda = QMenu(self.menubar)
        self.menuAyuda.setObjectName(u"menuAyuda")
        MainWindow.setMenuBar(self.menubar)
        self.statusbar = QStatusBar(MainWindow)
        self.statusbar.setObjectName(u"statusbar")
        MainWindow.setStatusBar(self.statusbar)

        self.menubar.addAction(self.menuArchivo.menuAction())
        self.menubar.addAction(self.menuAcciones.menuAction())
        self.menubar.addAction(self.menuPersonalizaci_n.menuAction())
        self.menubar.addAction(self.menuAyuda.menuAction())
        self.menuAcciones.addAction(self.actionNueva_Fila)
        self.menuAcciones.addAction(self.actionEliminar_Fila)
        self.menuAcciones.addSeparator()
        self.menuAcciones.addAction(self.actionMostrar_Ocultar_Fila_de_Filtros)
        self.menuAcciones.addAction(self.actionPermitir_extender_detalle)
        self.menuAcciones.addSeparator()
        self.menuAcciones.addAction(self.actionCopiar_tabal_al_portapapeles)
        self.menuAcciones.addAction(self.actionExportar_a_Excel)
        self.menuPersonalizaci_n.addAction(self.actiondefault_style)
        self.menuPersonalizaci_n.addAction(self.actionclassic_blue)
        self.menuPersonalizaci_n.addAction(self.actiondark)
        self.menuPersonalizaci_n.addAction(self.actionteal_green_style)
        self.menuPersonalizaci_n.addAction(self.actionvilaceo_blue)
        self.menuAyuda.addAction(self.actionAcerca_de)

        self.retranslateUi(MainWindow)

        QMetaObject.connectSlotsByName(MainWindow)
    # setupUi

    def retranslateUi(self, MainWindow):
        MainWindow.setWindowTitle(QCoreApplication.translate("MainWindow", u"MainWindow", None))
        self.actionNueva_Fila.setText(QCoreApplication.translate("MainWindow", u"Nueva fila", None))
        self.actionEliminar_Fila.setText(QCoreApplication.translate("MainWindow", u"Eliminar fila", None))
        self.actionMostrar_Ocultar_Fila_de_Filtros.setText(QCoreApplication.translate("MainWindow", u"Mostrar/Ocultar Fila de Filtros", None))
        self.actionPermitir_extender_detalle.setText(QCoreApplication.translate("MainWindow", u"Permitir extender detalle", None))
        self.actionCopiar_tabal_al_portapapeles.setText(QCoreApplication.translate("MainWindow", u"Copiar tabal al portapapeles", None))
        self.actionExportar_a_Excel.setText(QCoreApplication.translate("MainWindow", u"Exportar a Excel", None))
        self.actiondefault_style.setText(QCoreApplication.translate("MainWindow", u"default_style", None))
        self.actionclassic_blue.setText(QCoreApplication.translate("MainWindow", u"classic_blue", None))
        self.actiondark.setText(QCoreApplication.translate("MainWindow", u"dark", None))
        self.actionteal_green_style.setText(QCoreApplication.translate("MainWindow", u"teal_green_style", None))
        self.actionvilaceo_blue.setText(QCoreApplication.translate("MainWindow", u"vilaceo_blue", None))
        self.actionAcerca_de.setText(QCoreApplication.translate("MainWindow", u"Acerca de...", None))
        self.menuArchivo.setTitle(QCoreApplication.translate("MainWindow", u"Archivo", None))
        self.menuAcciones.setTitle(QCoreApplication.translate("MainWindow", u"Acciones", None))
        self.menuPersonalizaci_n.setTitle(QCoreApplication.translate("MainWindow", u"Personalizaci\u00f3n", None))
        self.menuAyuda.setTitle(QCoreApplication.translate("MainWindow", u"Ayuda", None))
    # retranslateUi

