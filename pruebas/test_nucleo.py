"""Pruebas de la lectura y la búsqueda. Uso: python -m unittest discover pruebas"""
import codecs
import os
import re
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from trazaviva import RECURSOS, VERSION, llamadas, registro, textos  # noqa: E402
from trazaviva.documento import Documento, Lineas, compilar, comprimir, encaja, filas_de  # noqa: E402
from trazaviva.lector import Seguimiento  # noqa: E402
from trazaviva.llamadas import Interprete  # noqa: E402
from trazaviva.odbc import sin_clave  # noqa: E402


class Lectura(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.ruta = Path(carpeta.name) / "a.log"

    def escribir(self, datos, modo="ab"):
        with open(self.ruta, modo) as f:
            f.write(datos)

    def test_lineas_a_medias(self):
        self.escribir(b"uno\r\ndos\nmed")
        s = Seguimiento(self.ruta)
        self.assertEqual(s.paso()[:2], (["uno", "dos"], "med"))
        self.escribir("io ñ".encode()[:-1])  # carácter partido entre dos lecturas
        self.assertEqual(s.paso()[:2], ([], "medio "))
        self.escribir("ñ\n".encode()[1:])
        self.assertEqual(s.paso()[:2], (["medio ñ"], ""))

    def test_rotacion(self):
        self.escribir(b"viejo\n")
        s = Seguimiento(self.ruta)
        s.paso()
        os.rename(self.ruta, str(self.ruta) + ".1")
        self.escribir(b"fichero nuevo, mas largo que el anterior\n")
        x = s.paso()
        self.assertEqual((x[0], x[4]), (["fichero nuevo, mas largo que el anterior"], True))
        self.escribir(b"x\n", "wb")  # mismo fichero, vaciado y reescrito
        x = s.paso()
        self.assertEqual((x[0], x[4]), (["x"], True))

    def test_se_puede_renombrar_mientras_se_lee(self):
        from trazaviva.lector import abrir
        self.escribir(b"a\n")
        with abrir(self.ruta):
            os.rename(self.ruta, str(self.ruta) + ".1")

    def test_codificaciones(self):
        for c in ("utf-8", "utf-8-sig", "utf-16", "cp1252"):
            self.escribir("año\nñu\n".encode(c), "wb")
            self.assertEqual(Seguimiento(self.ruta).paso()[0], ["año", "ñu"], c)

    def test_fichero_grande(self):
        self.escribir(b"".join(b"linea %05d\n" % i for i in range(10000)))
        s = Seguimiento(self.ruta, 1000, 500)
        lineas = s.paso()[0]
        self.assertEqual((lineas[-1], len(lineas[0])), ("linea 09999", 11))
        self.assertLess(len(lineas), 50)
        s = Seguimiento(self.ruta, 120000)  # si no pasa del tamaño, entero
        self.assertEqual((len(s.paso()[0]), s.corte), (10000, 0))

    def test_lo_anterior_de_un_fichero_grande(self):
        todas = [f"{i} ñ\u0a0a\u0100 " + "x" * (i % 90) for i in range(3000)]
        for c in ("utf-8", "utf-8-sig", "utf-16", "utf-16-be", "cp1252"):
            ruta = [x.replace("\u0a0a\u0100", "") for x in todas] if c == "cp1252" else todas
            datos = "\r\n".join([*ruta, ""]).encode(c)
            self.escribir(codecs.BOM_UTF16_BE + datos if c == "utf-16-be" else datos, "wb")
            with mock.patch("trazaviva.lector.TROZO", 7001), mock.patch("trazaviva.lector.LINEA", 100000):
                s = Seguimiento(self.ruta, 1000, 5000)
                lineas, mas = [], True
                while mas:
                    x, _, _, mas, _ = s.paso()
                    lineas += x
                while s.contado < s.corte:
                    s.contar()
                self.assertEqual(s.saltos, 3000 - len(lineas), c)
                while s.inicio:
                    lineas = s.previo() + lineas
            self.assertEqual(lineas, ruta, c)

    def test_lo_anterior_se_pierde_al_rotar(self):
        self.escribir(b"linea\n" * 1000)
        s = Seguimiento(self.ruta, 1000, 500)
        s.paso()
        os.rename(self.ruta, str(self.ruta) + ".1")
        self.escribir(b"linea\n" * 2000)
        self.assertEqual((s.previo(), s.contar()), (None, None))
        x = s.paso()
        self.assertEqual((len(x[0]), x[4], s.inicio), (2000, True, 0))

    def test_linea_descomunal(self):
        self.escribir(b"x" * 50000 + b"\n" + b"y" * 50000 + b"\nfin\n")
        with mock.patch("trazaviva.lector.TROZO", 1000), mock.patch("trazaviva.lector.LINEA", 8000):
            s = Seguimiento(self.ruta, 1000, 100)
            s.paso()
            while s.inicio:
                self.assertTrue(s.previo())


class Version(unittest.TestCase):
    def test_misma_version_en_el_exe(self):
        texto = (Path(__file__).resolve().parent.parent / "version_exe.txt").read_text(encoding="utf-8")
        self.assertEqual(texto.count(f'Version", "{VERSION}"'), 2)


class Log(unittest.TestCase):
    def test_niveles_en_cualquier_idioma(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.addCleanup(setattr, registro, "RUTA", registro.RUTA)
        self.addCleanup(textos.poner_idioma, "es")
        registro.RUTA = Path(carpeta.name) / "sin" / "crear" / "app.log"
        for idioma, _ in textos.IDIOMAS:
            textos.poner_idioma(idioma)
            for nivel in ("ERROR", "AVISO", "INFO", "DETALLE"):
                registro.escribir(nivel, "x")
        lineas = registro.RUTA.read_text(encoding="utf-8").splitlines()
        self.assertEqual([registro.nivel(x) for x in lineas], ["ERROR", "AVISO", "INFO", "DETALLE"] * 3)
        self.assertIn(" WARNING x", lineas[5])
        self.assertEqual({x[27:] for x in lineas}, {" x"})


class Busqueda(unittest.TestCase):
    def test_no_distingue_mayusculas(self):
        self.assertTrue(encaja(compilar("ERROR", True), "un error"))
        self.assertTrue(encaja(compilar("a.b", False), "A.B"))
        self.assertFalse(encaja(compilar("a.b", False), "axb"))
        self.assertIs(compilar("(", True), False)

    def test_linea_a_medias_que_cambia(self):
        d, rx = Documento("a", "a"), compilar("error", True)
        e = d.escaneo(("q", rx), lambda x: encaja(rx, x))
        d.anadir(["error", "nada"], "err")
        d.avanzar()
        self.assertEqual(list(e.aciertos), [0])
        d.anadir(["error fin"])
        d.avanzar()
        self.assertEqual((list(e.aciertos), len(d.lineas)), ([0, 2], 3))

    def test_lineas_comprimidas(self):
        d, todas = Documento("a", "a"), []
        for vuelta in range(40):
            nuevas = [f"ñ {vuelta} {i} \x0b" for i in range(vuelta * 13)]
            d.anadir(nuevas, "a medias")
            todas += nuevas
        d.anadir(["fin"])
        todas.append("fin")
        self.assertGreater(len(d.lineas.cerrados), 5)
        self.assertEqual((len(d.lineas), d.lineas[:]), (len(todas), todas))
        for a, b in ((0, 1), (1000, 1050), (1023, 4097), (len(todas) - 3, len(todas) + 9), (Lineas.BLOQUE, Lineas.BLOQUE)):
            self.assertEqual(d.lineas[a:b], todas[a:b])
        self.assertEqual([d.lineas[i] for i in (0, 1023, 1024, -1)], [todas[i] for i in (0, 1023, 1024, -1)])

    def test_lineas_por_delante(self):
        todas = [f"linea {i}" for i in range(9000)]
        d = Documento("a", "a")
        uno = d.escaneo(("a", 1), lambda x: x.endswith("7"))
        d.anadir(todas[7000:], "med")
        d.avanzar()
        d.actual, d.arriba, d.delante = 5, 3, 7000
        d.anteponer([comprimir(todas[a:a + 1024]) for a in range(7000 - 4096, 7000, 1024)], 4096)
        d.avanzar(5)
        otro = d.escaneo(("b", 1), lambda x: x.endswith("77"))
        d.anteponer([comprimir(todas[:856]), *(comprimir(todas[a:a + 1024]) for a in range(856, 2904, 1024))], 2904)
        d.anadir(["linea 9000"])
        todas.append("linea 9000")
        while not d.avanzar(0.0001):
            pass
        self.assertEqual((d.actual, d.arriba, d.delante, d.numero_linea(5)), (7005, 7003, 0, 6))
        self.assertEqual((len(d.lineas), d.lineas[:]), (9001, todas))
        self.assertEqual([d.lineas[i] for i in (0, 855, 856, 2904, 9000)], [todas[i] for i in (0, 855, 856, 2904, 9000)])
        self.assertEqual(d.lineas[850:2000], todas[850:2000])
        self.assertEqual(list(uno.aciertos), [i for i in range(9001) if i % 10 == 7])
        self.assertEqual(list(otro.aciertos), [i for i in range(9001) if i % 100 == 77])
        self.assertEqual((uno.aciertos[-1], uno.aciertos[2:4]), (8997, [27, 37]))

    def test_busquedas_a_la_vez(self):
        d, textos = Documento("a", "a"), [f"linea {i}" for i in range(5000)]
        uno = d.escaneo(("a", 1), lambda x: x.endswith("7"))
        d.anadir(textos[:3000])
        d.avanzar(5)
        otro = d.escaneo(("b", 1), lambda x: x.endswith("77"))
        d.anadir(textos[3000:])
        while not d.avanzar(0.0001):
            pass
        self.assertEqual(list(uno.aciertos), [i for i in range(5000) if i % 10 == 7])
        self.assertEqual(list(otro.aciertos), [i for i in range(5000) if i % 100 == 77])

    def test_llamadas_odbc(self):
        d = Documento("o", "o", "una")
        x = dict(fn="Execute", ms=5, info="SELECT 1", params=[], h="0x1", error=None, pid=1, app="a", hora="1", n=None, cols=(), filas=b"")
        for k in range(3):
            d.anadir_llamada({**x, "k": k})
        d.anadir_llamada(dict(upd=1, k=1, pid=1, n=2, cols=["ñ"], filas=[["á"], [None]]))
        d.anadir_llamada(dict(upd=1, k=1, pid=1, n=900))
        self.assertEqual((filas_de(d.llamadas[1]), d.llamadas[1]["n"], filas_de(d.llamadas[0])), ([["á"], [None]], 900, []))
        self.assertEqual((d.rachas[0]["n"], len(d.lineas)), (3, 3))
        self.assertIn("900", d.lineas[1])

    def test_claves_ocultas(self):
        self.assertEqual(sin_clave("DSN=a;PWD={x;y};UID=b"), "DSN=a;PWD=***;UID=b")


class LlamadasODBC(unittest.TestCase):
    """Anotaciones como las que hace recursos/agente.c."""

    @staticmethod
    def bloque(b):
        return struct.pack("<i", -1) if b is None else struct.pack("<i", len(b)) + b

    def nota(self, que, formato="", *v, h=9):
        return struct.pack("<BQ" + formato, que, h, *v)

    def consulta(self, sql, params=b"\0\0", r=0):
        return (self.nota(1, "BBqB", 5, 0, 1_000_500, 1) + self.bloque(sql) + params + struct.pack("<qh", 2500, r)
                + self.bloque(None if r == 0 else "HY000 mal".encode("utf-16-le")))

    def dato(self, c, tipo, b, estado=0):
        return self.nota(4, "h", c) + struct.pack("<hBi", tipo, estado, len(b or b"")) + self.bloque(b)

    def test_consulta_con_filas(self):
        params = struct.pack("<hhBhBi", 1, 1, 0, 4, 0, 4) + self.bloque(struct.pack("<i", -7))
        b = (self.consulta("año".encode("cp1252"), params) + self.nota(2, "hB", 2, 0) + self.bloque(b"b")
             + self.nota(3) + self.dato(1, 1, b"x" * 501) + self.dato(2, 93, struct.pack("<hHHHHHI", 2024, 2, 1, 3, 4, 5, 120000000))
             + self.nota(3) + self.dato(1, 1, None, 1) + self.nota(5, "i", 2) + self.nota(6))
        i = Interprete("cp1252")
        llamada, filas = i.procesar(b)
        self.assertEqual((llamada["fn"], llamada["info"], llamada["params"]), ("ExecDirect", "año", [(1, "-7")]))
        self.assertEqual((llamada["t"], llamada["ms"], llamada["error"]), (1000, 2.5, None))
        self.assertEqual((filas["k"], filas["n"], filas["cols"]), (llamada["k"], 2, ["1", "b"]))
        self.assertEqual(filas["filas"], [["x" * 500 + "…", "2024-02-01 03:04:05.12"], [None, ""]])
        self.assertEqual(i.procesar(self.nota(7, "i", 5)), [])  # ya cerrada: no cambia nada

    def test_error_y_total(self):
        i = Interprete()
        self.assertEqual(i.procesar(self.consulta(b"mal", r=-1))[0]["error"], "HY000 mal")
        i.procesar(self.consulta(b"q") + self.nota(3) + self.nota(5, "i", 5000))
        self.assertEqual(i.procesar(self.nota(5, "i", 9000)), [{"upd": 1, "k": 2, "n": 9000}])

    def test_mismas_funciones(self):
        js = (RECURSOS / "agente.js").read_text(encoding="utf-8")
        nombres = re.findall(r"'(\w+)'", js[js.index("const FUNCIONES"):js.index("];")])
        c = (RECURSOS / "agente.c").read_text(encoding="utf-8")
        orden = re.search(r"enum \{ (DRIVERCONNECT.*?) \};", c, re.S)[1]
        enum = [x.strip() for x in orden.split(",") if x.strip() != "VISIBLES"]
        self.assertEqual([n.upper() for n in nombres], [x.split(" =")[0] for x in enum])
        self.assertEqual(tuple(nombres[:len(llamadas.FUNCIONES)]), llamadas.FUNCIONES)


if __name__ == "__main__":
    unittest.main()
