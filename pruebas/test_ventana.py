"""Pruebas de la ventana: filtro, búsqueda, botón de pausa, recuentos y ficheros grandes."""
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from PySide6.QtCore import QEvent, QObject, QPoint, QPointF, Qt  # noqa: E402
from PySide6.QtGui import QWheelEvent  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication, QPushButton, QWidget  # noqa: E402

from trazaviva import textos  # noqa: E402
from trazaviva.ajustes import Ajustes  # noqa: E402
from trazaviva.dialogos import DialogoAyuda  # noqa: E402
from trazaviva.documento import compilar, encaja  # noqa: E402
from trazaviva.ejemplos import HABITUALES, PIEZAS, TIPOS  # noqa: E402
from trazaviva.ventana import Ventana  # noqa: E402

app = QApplication.instance() or QApplication([])


def esperar(condicion, segundos=5):
    limite = time.monotonic() + segundos
    while not condicion() and time.monotonic() < limite:
        app.processEvents()
        time.sleep(.002)
    return condicion()


class EnVentana(unittest.TestCase):
    def setUp(self):
        textos.poner_idioma("es")
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.ruta = Path(carpeta.name) / "a.log"
        parche = mock.patch.object(Ajustes, "guardar", lambda _: None)
        parche.start()
        self.addCleanup(parche.stop)
        aj = Ajustes()
        aj.reglas, aj.filtro = [], False
        self.v = Ventana(aj)
        self.addCleanup(self.v.close)
        self.v.resize(1200, 760)
        self.v.show()

    def abrir(self, lineas):
        self.ruta.write_text("".join(x + "\n" for x in lineas))
        self.v.abrir_rutas([str(self.ruta)])
        self.assertTrue(esperar(lambda: len(self.v.doc.lineas) == len(lineas)))
        return self.v.doc

    def anadir(self, texto):
        with open(self.ruta, "a") as f:
            f.write(texto)

    def test_filtro(self):
        v, d = self.v, self.abrir([f"linea {i}" + (" fallo" if i % 100 == 7 else "") for i in range(5000)])
        self.assertFalse(v.panel.isVisible())
        v.boton_filtro.click()
        self.assertTrue(v.panel.isVisible())
        self.assertEqual(len(v.vista_filtro.doc.lineas), 0)
        v.buscador.setText("fallo")
        f = v.vista_filtro
        self.assertTrue(esperar(lambda: v.al_dia and len(f.doc.lineas) == 50))
        self.assertEqual(f.doc.lineas[1], "linea 107 fallo")
        self.assertEqual(f.numero_linea(1), 108)
        self.anadir("otra\nnuevo fallo\nfallo a med")
        self.assertTrue(esperar(lambda: len(f.doc.lineas) == 52))
        self.anadir("ias\n")
        self.assertTrue(esperar(lambda: f.doc.lineas[51] == "fallo a medias"))
        self.assertTrue(f.doc.seguir)
        f.verticalScrollBar().setValue(0)
        QTest.mouseClick(f.viewport(), Qt.MouseButton.LeftButton, pos=QPoint(200, f.rh + 3))  # segunda fila
        self.assertEqual((d.actual, f.doc.actual), (107, 1))
        self.assertTrue(d.arriba <= 107 < d.arriba + v.vista.filas())
        v.grab()
        v.buscador.clear()
        self.assertEqual((len(f.doc.lineas), len(d.lineas)), (0, 5003))
        v.boton_filtro.click()
        self.assertFalse(v.panel.isVisible())

    def test_filtro_con_reglas(self):
        v = self.v
        self.abrir(["uno", "dos", "tres"])
        v.aj.filtro = True
        v.aj.reglas = [{"texto": x, "re": True, "color": "#ffb3ad", "linea": True, "activa": True} for x in ("uno", "tres")]
        v.reglas_cambiadas()
        self.assertEqual(v.vista_filtro.doc.lineas[0:9], ["uno", "tres"])
        v.cambiar_tema()  # rehace la ventana
        self.assertEqual(v.vista_filtro.doc.lineas[0:9], ["uno", "tres"])

    def test_borrar_la_busqueda_vuelve_al_principio(self):
        v = self.v
        self.abrir(["x" * 400 + " fallo"] + ["corta"] * 300)
        v.buscador.setText("fallo")
        esperar(lambda: v.al_dia)
        v.paso(1)
        h = v.vista.horizontalScrollBar()
        self.assertGreater(h.value(), 0)
        v.buscador.clear()
        self.assertEqual(h.value(), 0)

    def test_un_clic_para_continuar(self):
        v, d = self.v, self.abrir(["linea"] * 500)
        self.assertEqual(v.pausa.text(), "Pausar")
        p = QPointF(300, 200)
        zona = v.vista.viewport()
        app.sendEvent(zona, QWheelEvent(p, zona.mapToGlobal(p), QPoint(), QPoint(0, 240), Qt.MouseButton.NoButton,
                                        Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False))
        self.assertEqual((v.pausa.text(), d.seguir), ("Continuar", False))
        v.pausa.click()
        self.assertEqual((v.pausa.text(), d.seguir, d.pausado), ("Pausar", True, False))
        v.pausa.click()
        self.assertEqual((v.pausa.text(), d.pausado), ("Continuar", True))
        v.pausa.click()
        self.assertEqual((v.pausa.text(), d.pausado), ("Pausar", False))

    def test_el_recuento_se_puede_leer(self):
        v = self.v
        self.abrir([f"linea {i} fallo" for i in range(300000)])
        vistos, poner = [], v.cuenta.setText
        with mock.patch.object(v.cuenta, "setText", lambda s: (vistos.append(s), poner(s))):
            v.buscador.setText("fallo|linea")
            self.assertTrue(esperar(lambda: v.al_dia and v.cuenta.text() == "300.000 líneas", 20))
        self.assertEqual(vistos[0], "Buscando…")
        self.assertLess(len(vistos), 8)

    def grande(self, lineas=60000):
        """Abre un fichero que pasa del tamaño a partir del cual se empieza por el final."""
        for nombre, valor in (("ENTERO", 1000), ("FINAL", 20000), ("TROZO", 40000)):
            parche = mock.patch("trazaviva.lector." + nombre, valor)
            parche.start()
            self.addCleanup(parche.stop)
        self.ruta.write_text("".join(f"linea {i:06}\n" for i in range(lineas)))
        self.v.abrir_rutas([str(self.ruta)])
        d = self.v.doc
        self.assertTrue(esperar(lambda: len(d.lineas) and d.delante))
        return d

    def test_fichero_grande_se_carga_al_subir(self):
        v, d = self.v, self.grande()
        n = len(d.lineas)
        self.assertLess(n, 2000)
        self.assertEqual((d.delante, d.numero_linea(n - 1)), (60000 - n, 60000))
        self.assertIn("60.000 líneas", v.total.text())
        self.assertIn("Fichero grande", v.estado.text())
        self.assertFalse(v.anterior.isVisible())
        barra = v.vista.verticalScrollBar()
        d.actual = 500
        barra.setValue(300)
        vista = d.lineas[300]
        self.assertTrue(esperar(lambda: not d.cargando))
        self.assertGreater(len(d.lineas), n + 10000)
        self.assertLess(len(d.lineas), 60000)
        self.assertEqual((d.lineas[barra.value()], d.lineas[d.actual]), (vista, f"linea {d.numero_linea(d.actual) - 1:06}"))
        self.anadir("linea 060000\n")
        while d.inicio:
            barra.setValue(0)
            self.assertTrue(esperar(lambda: not d.cargando))
        self.assertTrue(esperar(lambda: len(d.lineas) == 60001))
        self.assertEqual(d.lineas[:], [f"linea {i:06}" for i in range(60001)])
        self.assertEqual((d.delante, d.numero_linea(0)), (0, 1))
        self.assertNotIn("Fichero grande", v.estado.text())

    def test_buscar_tambien_en_lo_anterior(self):
        v, d = self.v, self.grande()
        v.boton_filtro.click()
        v.buscador.setText("00$")
        esperar(lambda: v.al_dia)
        f = v.vista_filtro
        self.assertTrue(v.anterior.isVisible())
        self.assertLess(len(f.doc.lineas), 20)
        f.verticalScrollBar().setValue(0)
        f.doc.seguir, f.doc.arriba = False, 0
        v.boton_anterior.click()
        self.assertEqual(v.boton_anterior.text(), "Parar")
        v.boton_anterior.click()
        self.assertEqual(v.boton_anterior.text(), "Buscar también en lo anterior")
        v.boton_anterior.click()
        v.paso(-1)
        marcada, vistos, poner = d.lineas[d.actual], [], v.cuenta.setText
        parche = mock.patch.object(v.cuenta, "setText", lambda s: (vistos.append(s), poner(s)))
        parche.start()
        self.addCleanup(parche.stop)
        self.assertTrue(esperar(lambda: not d.inicio and v.al_dia and len(f.doc.lineas) == 600, 20))
        self.assertFalse(v.anterior.isVisible())
        self.assertEqual((f.doc.lineas[0], f.numero_linea(1), f.numero_linea(599)), ("linea 000000", 101, 59901))
        self.assertEqual((d.lineas[d.actual], d.actual), (marcada, 59900))
        self.assertNotIn("Buscando…", vistos)
        v.paso(1)
        self.assertEqual(d.actual, 0)

    def test_fichero_grande_que_rota(self):
        v, d = self.v, self.grande()
        n = len(d.lineas)
        self.ruta.write_text("nueva\n")
        self.assertTrue(esperar(lambda: d.lineas[-1] == "nueva"))
        self.assertEqual((d.inicio, d.numero_linea(n)), (0, 60001))
        self.assertNotIn("Fichero grande", v.estado.text())

    def test_ejemplos_de_la_ayuda(self):
        for codigo, _, si, no in [x for _, _, dos in HABITUALES + TIPOS for x in dos]:
            rx = compilar(codigo, True)
            self.assertTrue(encaja(rx, si), codigo)
            self.assertFalse(encaja(rx, no), codigo)
        self.assertTrue(all(len(dos) == 2 for _, _, dos in HABITUALES + TIPOS))
        for idioma in ("en", "pt"):
            textos.poner_idioma(idioma)
            for x in [d for _, d in PIEZAS] + [y for n, _, dos in HABITUALES + TIPOS for y in (n, dos[0][1], dos[1][1])]:
                self.assertTrue(x in textos._textos[idioma], x)
        self.v.ver_ayuda()
        self.assertTrue("¿Quieres más detalle? La explicación completa, con más ejemplos, está en el manual." in textos._textos[idioma])

    def test_las_hojas_de_la_ayuda_se_ensenan_enteras(self):
        total = [sum(len(dos) for _, _, dos in HABITUALES), sum(len(dos) for _, _, dos in TIPOS), len(PIEZAS)]
        botones = lambda i: len(self.v.ayuda.hojas.widget(i).findChildren(QPushButton))
        self.v.ver_ayuda()
        self.assertEqual([botones(i) for i in range(3)], [total[0], 0, 0])
        self.v.ayuda.grupo.button(1).click()  # antes de que se haya creado sola
        self.assertEqual([botones(i) for i in range(3)], [total[0], total[1], 0])
        self.assertTrue(esperar(lambda: not self.v.ayuda.resto.isActive()))
        for i in (2, 0, 1):
            self.v.ayuda.grupo.button(i).click()
            self.assertEqual([botones(i) for i in range(3)], total)

    def test_cambiar_de_tema_no_abre_otras_ventanas(self):
        class Vigia(QObject):
            vistas = []

            def eventFilter(self, w, e):
                if e.type() == QEvent.Type.Show and isinstance(w, QWidget) and w.isWindow():
                    self.vistas.append(w)
                return False

        self.abrir(["uno", "dos"])
        self.v.boton_filtro.click()
        self.v.ver_ayuda()
        self.v.ayuda.close()
        vigia = Vigia()
        app.installEventFilter(vigia)
        self.addCleanup(app.removeEventFilter, vigia)
        self.v.cambiar_tema()
        sitios = lambda: [(type(w).__name__, w.isVisible() and w.geometry().getRect()) for w in self.v.centralWidget().findChildren(QWidget)]
        antes = sitios()  # cada pieza queda en su sitio antes de pintarse
        app.processEvents()
        self.assertEqual(sitios(), antes)
        self.assertEqual(vigia.vistas, [])
        self.assertTrue(self.v.panel.isVisible())
        self.assertEqual(self.v.findChildren(DialogoAyuda), [])

    def test_las_piezas_se_pueden_escribir_por_dentro(self):
        self.v.insertar("(?=)")
        self.v.insertar("a")
        self.assertEqual(self.v.buscador.text(), "(?=a)")


if __name__ == "__main__":
    unittest.main()
