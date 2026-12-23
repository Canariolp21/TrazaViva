"""Contenido de una pestaña: líneas de un fichero o llamadas ODBC, y sus búsquedas."""
import json
import re
import time
import zlib
from array import array
from collections import OrderedDict

from .textos import segundos, t


def compilar(texto, es_regex):
    """Expresión sin distinguir mayúsculas; None si no hay texto, False si no es válida."""
    if not texto:
        return None
    try:
        return re.compile(texto if es_regex else re.escape(texto), re.IGNORECASE)
    except (re.error, OverflowError, RecursionError):
        return False


def encaja(rx, linea):
    m = rx.search(linea)
    return bool(m) and m.end() > m.start()


class Lineas:
    """Lista de líneas que ocupa poca memoria: todo menos el final se guarda comprimido, por bloques."""
    BLOQUE = 1024

    def __init__(self):
        self.cerrados = []
        self.abierto = []
        self.recientes = OrderedDict()  # últimos bloques leídos, ya descomprimidos

    def __len__(self):
        return len(self.cerrados) * self.BLOQUE + len(self.abierto)

    def _bloque(self, b):
        if b in self.recientes:
            self.recientes.move_to_end(b)
            return self.recientes[b]
        lineas = zlib.decompress(self.cerrados[b]).decode("utf-8", "surrogatepass").split("\n")
        self.recientes[b] = lineas
        if len(self.recientes) > 4:
            self.recientes.popitem(last=False)
        return lineas

    def __getitem__(self, i):
        n, c = len(self), len(self.cerrados)
        if isinstance(i, slice):
            a, z, _ = i.indices(n)
            partes = []
            while a < z:
                b = a // self.BLOQUE
                if b >= c:
                    partes += self.abierto[a - c * self.BLOQUE:z - c * self.BLOQUE]
                    break
                fin = min(z, (b + 1) * self.BLOQUE)
                partes += self._bloque(b)[a - b * self.BLOQUE:fin - b * self.BLOQUE]
                a = fin
            return partes
        i = i + n if i < 0 else i
        if not 0 <= i < n:
            raise IndexError(i)
        b, k = divmod(i, self.BLOQUE)
        return self.abierto[i - c * self.BLOQUE] if b >= c else self._bloque(b)[k]

    def __iadd__(self, lineas):
        # El último bloque queda siempre sin comprimir: ahí se sustituye la línea a medias.
        B = self.BLOQUE
        self.abierto += lineas
        cerrar = max(0, len(self.abierto) // B - 1)
        for a in range(0, cerrar * B, B):
            self.cerrados.append(zlib.compress("\n".join(self.abierto[a:a + B]).encode("utf-8", "surrogatepass"), 1))
        if cerrar:
            self.abierto = self.abierto[cerrar * B:]
        return self

    def append(self, linea):
        self += [linea]

    def pop(self):
        return self.abierto.pop()

    def clear(self):
        self.__init__()


class LineasODBC:
    """Las líneas de una pestaña ODBC se componen al mostrarlas: solo se guardan las llamadas."""

    def __init__(self, doc):
        self.doc = doc

    def __len__(self):
        return len(self.doc.llamadas)

    def __getitem__(self, i):
        x = self.doc.llamadas[i]
        return [self.doc.texto_llamada(d) for d in x] if isinstance(i, slice) else self.doc.texto_llamada(x)

    def clear(self):
        pass  # las vacía el documento con sus llamadas


def filas_de(d):
    """Filas devueltas por una llamada ODBC (se guardan comprimidas)."""
    return json.loads(zlib.decompress(d["filas"])) if d["filas"] else []


class Escaneo:
    """Líneas que cumplen una prueba. Lo hace avanzar el documento, a trozos."""

    def __init__(self, prueba):
        self.prueba = prueba
        self.aciertos = array("I")
        self.hechas = 0

    def recortar(self, n):
        self.hechas = min(self.hechas, n)
        while self.aciertos and self.aciertos[-1] >= n:
            self.aciertos.pop()


ANCHOS = (14, 7, 18, 14, 11, 8, 12)


def fila_odbc(celdas, todas):
    return "".join(f"{str(c)[:a - 1]:<{a}}" for i, (c, a) in enumerate(zip(celdas, ANCHOS))
                   if todas or i not in (1, 2)) + celdas[7]


def cabecera_odbc(todas):
    return fila_odbc([t("Hora"), "PID", t("Aplicación"), t("Función"), t("Resultado"), t("Filas"),
                      t("Tiempo (s)"), t("Información")], todas)


class Documento:
    def __init__(self, nombre, ruta, odbc=""):
        self.nombre, self.ruta = nombre, ruta
        self.odbc = odbc            # "", "una" o "todas"
        self.fuente = None          # hilo que lee el fichero o sigue la aplicación
        self.llamadas = []
        self.lineas = LineasODBC(self) if odbc else Lineas()
        self.parcial = False        # la última línea aún no tiene salto de línea
        self.bytes = self.previos = self.ultimo = 0
        self.cada = 1000            # ms; 0 = automático
        self.pausado = False
        self.aviso = ""
        self.estado = ("", "")      # solo ODBC
        self.escaneos = {}
        self.sin_ver = 0            # líneas llegadas mientras se miraba otra pestaña
        self.debajo = 0             # líneas llegadas mientras se miraba más arriba
        self.seguir = True
        self.arriba = 0
        self.actual = None
        self.seleccion = None
        self.nuevas = (0, 0.0)      # primera línea del último lote y cuándo llegó
        self.vaciar()

    def vaciar(self):
        self.lineas.clear()
        self.escaneos.clear()
        self.llamadas = []
        self.por_clave = {}
        self.textos = {}
        self.ultima_racha = {}
        self.rachas = []
        self.debajo = self.arriba = 0
        self.actual = self.seleccion = None
        self.seguir = True
        if self.odbc:
            self.bytes = 0

    def anadir(self, lineas, parcial=""):
        """Añade líneas completas y, si la hay, la última todavía sin terminar."""
        if self.parcial:
            self.lineas.pop()
            for e in self.escaneos.values():
                e.recortar(len(self.lineas))
        antes = len(self.lineas)
        self.lineas += lineas
        self.parcial = bool(parcial)
        if parcial:
            self.lineas.append(parcial)
        self.nuevas = (antes, time.monotonic())
        return len(lineas)

    def anadir_llamada(self, d):
        clave = (d["pid"], d["k"])
        if d.get("upd"):
            i = self.por_clave.get(clave)
            if i is None:
                return 0
            x = self.llamadas[i]
            x["n"] = d["n"]
            if d.get("filas"):
                x["cols"] = tuple(self.unico(str(c)) for c in d["cols"])
                x["filas"] = zlib.compress(json.dumps(d["filas"], ensure_ascii=False).encode("utf-8", "surrogatepass"), 1)
            return 0
        i = len(self.llamadas)
        for c in ("info", "app", "fn", "h"):
            d[c] = self.unico(d[c])
        d["racha"] = None
        if d["fn"] in ("Execute", "ExecDirect"):
            self.por_clave[clave] = i
            r = self.ultima_racha.get(d["pid"])
            if not r or r["sql"] != d["info"]:
                r = self.ultima_racha[d["pid"]] = {"sql": d["info"], "n": 0, "en": i}
                self.rachas.append(r)
            r["n"] += 1
            d["racha"] = r
        self.llamadas.append(d)
        self.bytes += len(d["info"])
        return 1

    def unico(self, texto):
        """La misma cadena para textos iguales: las consultas se repiten mucho."""
        return self.textos.setdefault(texto, texto)

    def texto_llamada(self, d):
        info = " ".join(d["info"].split()) or (t("(preparada antes de conectarse)") if d["fn"] == "Execute" else "")
        return fila_odbc([d["hora"], d["pid"], d["app"], d["fn"], "Error" if d["error"] is not None else "Success",
                          "" if d["n"] is None else d["n"], segundos(d["ms"]), info[:4000]], self.odbc == "todas")

    def traducir(self):
        if self.odbc:
            self.escaneos.clear()

    def escaneo(self, clave, prueba, llamadas=False):
        """Búsqueda guardada por clave = (nombre, criterio); se rehace si cambia el criterio."""
        nombre, criterio = clave   # la prueba es una expresión regular o una función
        viejo = self.escaneos.get(nombre)
        if not viejo or viejo.criterio != criterio:
            viejo = self.escaneos[nombre] = Escaneo(prueba)
            viejo.criterio = criterio
            viejo.llamadas = llamadas
        return viejo

    def conservar(self, nombres):
        self.escaneos = {n: e for n, e in self.escaneos.items() if n in nombres}

    def avanzar(self, segundos_max=0.012):
        """Adelanta las búsquedas pendientes; True si ya están todas al día."""
        hasta = time.perf_counter() + segundos_max
        n = len(self.lineas)
        # Todas las búsquedas recorren juntas cada trozo, para componerlo o descomprimirlo una sola vez.
        while faltan := [e for e in self.escaneos.values() if e.hechas < n]:
            if time.perf_counter() > hasta:
                return False
            base = min(e.hechas for e in faltan)
            fin = min(n, (base // Lineas.BLOQUE + 1) * Lineas.BLOQUE)
            trozo = None
            for e in faltan:
                if e.hechas >= fin:
                    continue
                desde, prueba = e.hechas, e.prueba
                if e.llamadas:
                    elementos = self.llamadas[desde:fin]
                else:
                    trozo = trozo or self.lineas[base:fin]
                    elementos = trozo[desde - base:] if desde > base else trozo
                if isinstance(prueba, re.Pattern):  # lo mismo que encaja(), sin una llamada por línea
                    buscar = prueba.search
                    e.aciertos.extend([i for i, x in enumerate(elementos, desde) if (m := buscar(x)) and m.end() > m.start()])
                else:
                    e.aciertos.extend([i for i, x in enumerate(elementos, desde) if prueba(x)])
                e.hechas = fin
        return True
