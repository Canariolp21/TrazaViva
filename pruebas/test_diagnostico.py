"""Pruebas de la ventana Diagnóstico, sin mostrarla. No tocan los ajustes ni el log de quien las ejecuta."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from PySide6.QtGui import QShortcut  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from trazaviva import VERSION, registro, textos  # noqa: E402
from trazaviva.ajustes import Ajustes  # noqa: E402
from trazaviva.dialogos import DialogoDiagnostico  # noqa: E402
from trazaviva.ventana import Ventana  # noqa: E402

app = QApplication.instance() or QApplication([])


class Diagnostico(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.salida = Path(carpeta.name) / "copia.txt"
        for objeto, nombre, valor in ((registro, "RUTA", Path(carpeta.name) / "log" / "app.log"), (registro, "activo", False),
                                      (Ajustes, "guardar", lambda _: None)):
            cambio = mock.patch.object(objeto, nombre, valor)
            cambio.start()
            self.addCleanup(cambio.stop)
        textos.poner_idioma("es")
        self.v = Ventana(Ajustes())
        self.addCleanup(self.v.close)

    def abrir(self):
        self.v.diagnostico()
        return self.v.sueltas[DialogoDiagnostico]

    def apuntar(self, *lineas):
        for nivel, texto in lineas:
            registro.escribir(nivel, texto)

    def test_version_a_la_vista(self):
        self.assertEqual(self.v.windowTitle(), f"TrazaViva {VERSION}")
        self.v.abrir_rutas([__file__])
        self.assertEqual(self.v.windowTitle(), f"{Path(__file__).name} · TrazaViva {VERSION}")
        self.assertIn(VERSION, self.abrir().windowTitle())

    def test_se_abre_con_el_teclado(self):
        atajo = next(a for a in self.v.findChildren(QShortcut) if a.key().toString() == "Ctrl+Shift+W")
        atajo.activated.emit()
        self.assertIn(DialogoDiagnostico, self.v.sueltas)

    def test_filtros_busqueda_y_recuento(self):
        self.apuntar(("INFO", "uno"), ("AVISO", "dos"), ("ERROR", "tres"), ("DETALLE", "cuatro"))
        d = self.abrir()
        self.assertEqual([len(d.vistas), d.info.text().split(" · ")[:2]], [4, ["4 registros", "mostrando 4"]])
        for n, texto in ((1, "uno"), (2, "dos"), (3, "tres")):
            d.filtros.button(n).click()
            self.assertEqual([x[28:] for x in d.vistas], [texto])
            self.assertEqual(d.texto.toPlainText(), "\n".join(d.vistas))
        d.filtros.button(0).click()
        d.q.setText("TRES")
        self.assertEqual(len(d.vistas), 1)
        d.q.setText("no está")
        self.assertEqual([d.vistas, d.copia.isEnabled(), d.texto.toPlainText()], [[], False, ""])

    def test_sigue_en_directo_y_respeta_la_posicion(self):
        self.apuntar(*[("INFO", f"línea {i}") for i in range(200)])
        d, barra = self.abrir(), None
        barra = d.texto.verticalScrollBar()
        self.apuntar(("ERROR", "nueva ñ"))
        d.leer()
        self.assertTrue(d.texto.toPlainText().endswith("nueva ñ"))
        self.assertEqual(barra.value(), barra.maximum())
        barra.setValue(10)
        self.assertFalse(d.seguir.isChecked())
        self.apuntar(("INFO", "otra"))
        d.leer()
        self.assertEqual([barra.value(), len(d.vistas)], [10, 202])
        d.seguir.setChecked(True)
        self.assertEqual(barra.value(), barra.maximum())

    def test_activar_vaciar_guardar_y_cambiar_de_idioma(self):
        d = self.abrir()
        self.assertFalse(registro.RUTA.exists())
        self.assertFalse(d.vaciar.isEnabled())
        d.si.click()
        self.assertTrue(registro.activo and d.vistas)
        with mock.patch("trazaviva.dialogos.QFileDialog.getSaveFileName", return_value=(str(self.salida), "")):
            d.guarda.click()
        self.assertEqual(self.salida.read_text(encoding="utf-8-sig").splitlines(), d.vistas)
        d.copia.click()
        self.assertEqual(QApplication.clipboard().text(), "\n".join(d.vistas))
        d.q.setText("trazaviva")
        d.filtros.button(1).click()
        self.v.cambiar_idioma("en")
        d = self.abrir()
        self.assertEqual([d.q.text(), d.filtros.checkedId(), d.titulo.text()], ["trazaviva", 1, "Log on"])
        d.vaciar.click()
        self.assertTrue(d.lineas)  # el primer clic solo pide confirmarlo
        d.vaciar.click()
        self.assertEqual([d.lineas, registro.RUTA.stat().st_size], [[], 0])
        self.apuntar(("INFO", "trazaviva"))
        d.leer()
        self.assertEqual(len(d.vistas), 1)


if __name__ == "__main__":
    unittest.main()
