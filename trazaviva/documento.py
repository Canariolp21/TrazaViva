"""Contenido de una pestaña: líneas de un fichero o llamadas ODBC, y sus búsquedas."""
import bisect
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


BLOQUE = 1024  # líneas


def comprimir(lineas):
    return zlib.compress("\n".join(lineas).encode("utf-8", "surrogatepass"), 1)


def comprimir_bloques(lineas):
    """Las líneas en bloques comprimidos, seguidos en memoria: muchos trozos sueltos la fragmentan y en Windows frenan."""
    bloques = [comprimir(lineas[a:a + BLOQUE]) for a in range(0, len(lineas), BLOQUE)]
    todo, partes, a = memoryview(b"".join(bloques)), [], 0
    for b in bloques:
        partes.append(todo[a:a + len(b)])
        a += len(b)
    return partes


class Lineas:
    """Lista de líneas que ocupa poca memoria: todo menos el final se guarda comprimido, por bloques."""
    BLOQUE = BLOQUE

    def __init__(self):
        self.cerrados = []
        self.abierto = []
        self.hueco = 0                  # líneas que le faltan al primer bloque, si se añadió delante
        self.recientes = OrderedDict()  # últimos bloques leídos, ya descomprimidos

    def __len__(self):
        return len(self.cerrados) * self.BLOQUE + len(self.abierto) - self.hueco

    def _bloque(self, b):
        if b in self.recientes:
            self.recientes.move_to_end(b)
            return self.recientes[b]
        lineas = zlib.decompress(self.cerrados[b]).decode("utf-8", "surrogatepass").split("\n")
        if b == 0 and self.hueco:
            lineas = [""] * self.hueco + lineas
        self.recientes[b] = lineas
        if len(self.recientes) > 4:
            self.recientes.popitem(last=False)
        return lineas

    def __getitem__(self, i):
        n, c = len(self), len(self.cerrados)
        if isinstance(i, slice):
            a, z, _ = i.indices(n)
            a, z = a + self.hueco, z + self.hueco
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
        i += self.hueco
        b, k = divmod(i, self.BLOQUE)
        return self.abierto[i - c * self.BLOQUE] if b >= c else self._bloque(b)[k]

    def __iadd__(self, lineas):
        # El último bloque queda siempre sin comprimir: ahí se sustituye la línea a medias.
        B = self.BLOQUE
        self.abierto += lineas
        cerrar = max(0, len(self.abierto) // B - 1)
        if cerrar:
            self.cerrados += comprimir_bloques(self.abierto[:cerrar * B])
            self.abierto = self.abierto[cerrar * B:]
        return self

    def anteponer(self, bloques, n):
        """Pone delante n líneas en bloques ya comprimidos; solo el primero puede estar incompleto."""
        self.cerrados[:0] = bloques
        self.hueco = len(bloques) * self.BLOQUE - n
        self.recientes = OrderedDict((b + len(bloques), x) for b, x in self.recientes.items())

    def append(self, linea):
        self += [linea]

    def pop(self):
        return self.abierto.pop()

    def clear(self):
        self.__init__()


class LineasODBC:
    """Las líneas de una pestaña ODBC se componen al mostrarlas: solo se guardan las llamadas."""
    hueco = 0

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


class Aciertos:
    """Números de línea en orden. Crece por los dos lados sin rehacer nada: se guardan contados desde un cero
    que se mueve al llegar líneas delante, y los de delante, en su propia lista y del revés."""

    def __init__(self):
        self.cero = 1 << 31
        self.detras, self.delante = array("I"), array("I")

    def __len__(self):
        return len(self.delante) + len(self.detras)

    def __getitem__(self, i):
        if isinstance(i, slice):
            return [self[k] for k in range(*i.indices(len(self)))]
        n = len(self.delante)
        i = i + n + len(self.detras) if i < 0 else i
        return (self.delante[n - 1 - i] if i < n else self.detras[i - n]) - self.cero


class Escaneo:
    """Líneas que cumplen una prueba, buscadas entre `desde` y `hechas`. Lo hace avanzar el documento, a trozos."""

    def __init__(self, prueba):
        self.prueba = prueba
        self.aciertos = Aciertos()
        self.desde = self.hechas = 0

    def recortar(self, n):
        self.hechas = min(self.hechas, n)
        lista, tope = self.aciertos.detras, n + self.aciertos.cero
        while lista and lista[-1] >= tope:
            lista.pop()

    def anteponer(self, n):
        self.aciertos.cero -= n
        if self.hechas:  # si no ha empezado, las encontrará al avanzar
            self.desde += n
            self.hechas += n

    def buscar(self, elementos, i):
        """Los que cumplen, siendo i el número de línea del primero."""
        i += self.aciertos.cero
        if isinstance(self.prueba, re.Pattern):  # lo mismo que encaja(), sin una llamada por línea
            buscar = self.prueba.search
            return [k for k, x in enumerate(elementos, i) if (m := buscar(x)) and m.end() > m.start()]
        prueba = self.prueba
        return [k for k, x in enumerate(elementos, i) if prueba(x)]


class SoloAciertos:
    """Las líneas o llamadas cuyos números da numeros(), leídas del documento sin copiarlas."""

    def __init__(self, origen, numeros):
        self.origen, self.numeros = origen, numeros

    def __len__(self):
        return len(self.numeros())

    def __getitem__(self, i):
        origen, x = self.origen(), self.numeros()[i]
        return [origen[k] for k in x] if isinstance(i, slice) else origen[x]


class Filtrado:
    """Lo que enseña el panel de filtro: las líneas de un documento que cumplen la búsqueda o las reglas."""

    def __init__(self, doc, numeros):
        self.doc, self.numeros = doc, numeros
        self.odbc = doc.odbc
        self.lineas = SoloAciertos(lambda: doc.lineas, numeros)
        self.llamadas = SoloAciertos(lambda: doc.llamadas, numeros)
        self.seguir = True
        self.arriba = self.debajo = 0
        self.seleccion = None
        self.vistos = (None, 0)

    def _por_delante(self):
        lista = self.numeros()
        return lista, len(lista.delante) if isinstance(lista, Aciertos) else 0

    def descolocado(self):
        lista, n = self._por_delante()
        return self.vistos[0] is lista and self.vistos[1] != n

    def recolocar(self):
        """Si han aparecido coincidencias por delante, deja a la vista las mismas de antes."""
        antes, self.vistos = self.vistos, self._por_delante()
        lista, n = self.vistos
        if antes[0] is lista and (n := n - antes[1]):
            self.arriba += n
            if self.seleccion:
                self.seleccion = tuple((i + n, c) for i, c in self.seleccion)

    @property
    def actual(self):
        """Posición en el panel de la línea marcada en la traza, si está."""
        lista, i = self.numeros(), self.doc.actual
        k = len(lista) if i is None else bisect.bisect_left(lista, i)
        return k if k < len(lista) and lista[k] == i else None

    @property
    def nuevas(self):
        desde, cuando = self.doc.nuevas
        return bisect.bisect_left(self.numeros(), desde), cuando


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
        self.inicio = 0             # bytes del principio de un fichero grande que no se han cargado
        self.delante = 0            # líneas que hay en ellos; None si aún no se sabe
        self.cargando = False       # se está leyendo lo anterior
        self.hasta_el_principio = False
        self.vaciar()

    def vaciar(self):
        self.lineas.clear()
        self.escaneos.clear()
        self.llamadas = []
        self.por_clave = {}
        self.textos = {}
        self.ultima_racha = {}
        self.rachas = []
        self.debajo = self.arriba = self.previas = 0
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

    def anteponer(self, bloques, n):
        """Pone delante n líneas anteriores sin que se mueva lo que se está viendo."""
        if not n:
            return
        self.lineas.anteponer(bloques, n)
        for e in self.escaneos.values():
            e.anteponer(n)
        if self.delante is not None:
            self.delante -= n
        self.previas += n
        self.arriba += n
        self.nuevas = (self.nuevas[0] + n, self.nuevas[1])
        if self.actual is not None:
            self.actual += n
        if self.seleccion:
            self.seleccion = tuple((i + n, c) for i, c in self.seleccion)

    def numero_linea(self, i):
        """El número que tiene en el fichero; None mientras no se sepa cuántas hay antes."""
        return None if self.delante is None else self.delante + i + 1

    def total_lineas(self):
        """Las del fichero, también las que no se han cargado; sin contarlas aún, un cálculo por el tamaño."""
        n = len(self.lineas)
        if self.delante is not None:
            return self.delante + n
        return round(n * self.bytes / max(1, self.bytes - self.inicio))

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
        n, hueco = len(self.lineas), self.lineas.hueco
        # Todas las búsquedas recorren juntas cada trozo, para componerlo o descomprimirlo una sola vez.
        while faltan := [e for e in self.escaneos.values() if e.hechas < n]:
            if time.perf_counter() > hasta:
                return False
            base = min(e.hechas for e in faltan)
            fin = min(n, ((base + hueco) // BLOQUE + 1) * BLOQUE - hueco)
            trozo = None
            for e in faltan:
                if e.hechas >= fin:
                    continue
                desde = e.hechas
                if e.llamadas:
                    elementos = self.llamadas[desde:fin]
                else:
                    trozo = trozo or self.lineas[base:fin]
                    elementos = trozo[desde - base:] if desde > base else trozo
                e.aciertos.detras.extend(e.buscar(elementos, desde))
                e.hechas = fin
        # Lo que ha llegado por delante, hacia atrás.
        while tope := max((e.desde for e in self.escaneos.values()), default=0):
            if time.perf_counter() > hasta:
                return False
            base = max(0, (tope - 1 + hueco) // BLOQUE * BLOQUE - hueco)
            trozo = self.lineas[base:tope]
            for e in self.escaneos.values():
                if e.desde > base:
                    e.aciertos.delante.extend(reversed(e.buscar(trozo[:e.desde - base], base)))
                    e.desde = base
        return True
