"""Prueba de la lista de refresco: se abre por encima del desplegable y dentro de la ventana."""
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from PySide6.QtCore import QPoint  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from trazaviva import textos  # noqa: E402
from trazaviva.ajustes import Ajustes  # noqa: E402
from trazaviva.ventana import REFRESCOS, Ventana  # noqa: E402

app = QApplication.instance() or QApplication([])


class Refresco(unittest.TestCase):
    def test_lista_hacia_arriba(self):
        textos.poner_idioma("es")
        with mock.patch.object(Ajustes, "guardar", lambda _: None):
            ventana = Ventana(Ajustes())
            self.addCleanup(ventana.close)
            ventana.abrir_rutas([__file__])
            ventana.resize(ventana.minimumSize())
            ventana.show()
            for fila in range(len(REFRESCOS)):
                ventana.refresco.setCurrentIndex(fila)
                ventana.refresco.showPopup()
                lista = ventana.refresco.view().window().geometry()
                ventana.refresco.hidePopup()
                self.assertEqual(lista.bottom() + 1, ventana.refresco.mapToGlobal(QPoint(0, 0)).y())
                self.assertGreaterEqual(lista.top(), ventana.geometry().top())


if __name__ == "__main__":
    unittest.main()
