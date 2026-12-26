"""Hilo que lee un fichero de texto y avisa de cada línea nueva."""
import codecs
import os
import sys
import threading
import time

from PySide6.QtCore import QThread, Signal

from .documento import BLOQUE, comprimir, comprimir_bloques

TROZO = 1024 * 1024
ENTERO = 500 * TROZO        # hasta este tamaño, un fichero se lee entero
FINAL = 100 * TROZO         # de uno mayor se empieza por el final, y lo anterior se lee al subir
LINEA = 64 * TROZO          # una línea más larga puede quedar partida
AUTOMATICO = 100            # ms entre lecturas en «Automático»


def _abrir_compartido(ruta, _modo):
    """Abre en Windows sin impedir que otro programa renombre, borre o rote el fichero."""
    import ctypes
    import msvcrt
    from ctypes import wintypes as w
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateFileW.restype = w.HANDLE
    k.CreateFileW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, w.LPVOID, w.DWORD, w.DWORD, w.HANDLE]
    h = k.CreateFileW(str(ruta), 0x80000000, 0x7, None, 3, 0x80, None)  # leer; compartir todo; ya existente
    if h == ctypes.c_void_p(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    return msvcrt.open_osfhandle(h, os.O_RDONLY | os.O_BINARY)


def abrir(ruta):
    return open(ruta, "rb", opener=_abrir_compartido if sys.platform == "win32" else None)


def codificacion(muestra):
    if muestra.startswith(codecs.BOM_UTF8):
        return "utf-8-sig"
    if muestra.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return "utf-16"
    try:
        codecs.getincrementaldecoder("utf-8")().decode(muestra)
        return "utf-8"
    except UnicodeDecodeError:
        return "cp1252"


class Seguimiento:
    """Lectura incremental, sin hilos: cada paso() devuelve lo que se ha escrito desde el anterior.

    De un fichero muy grande lee solo el final. Lo anterior, hasta el byte `inicio`, se va leyendo
    hacia atrás con previo(), y contar() cuenta sus líneas sin guardarlas."""

    def __init__(self, ruta, entero=None, final=None):
        self.ruta = ruta
        self.entero, self.final = entero or ENTERO, final or FINAL
        self.id = None
        self.pos = 0
        self.cola = ""
        self.nombre = "utf-8"
        self.descodificador = None
        self.corte = self.inicio = 0    # desde dónde se empezó a leer y desde dónde está leído ya
        self.contado = self.saltos = 0  # hasta dónde se han contado los saltos de línea y cuántos hay

    def _empezar(self, f, tamano, nuevo):
        muestra = f.read(65536)
        self.nombre = codificacion(muestra)
        self.pos = 0
        # Un fichero ASCII puede recibir más tarde texto que no sea UTF-8.
        self.dudoso = self.nombre == "utf-8" and muestra.isascii()
        if tamano > self.entero and not nuevo:
            if self.nombre == "utf-16":
                self.nombre = "utf-16-be" if muestra.startswith(codecs.BOM_UTF16_BE) else "utf-16-le"
            self.pos = (tamano - self.final) // 2 * 2
            f.seek(self.pos)
            self.pos = self.corte = self.inicio = self.pos + max(0, self._tras_salto(f.read(LINEA)))
        self.descodificador = codecs.getincrementaldecoder(self.nombre)("replace")

    def _tras_salto(self, datos):
        """Dónde empieza la primera línea completa; -1 si no hay ninguna."""
        if not self.nombre.startswith("utf-16"):
            return datos.find(b"\n") + 1 or -1
        salto = "\n".encode(self.nombre)
        i = datos.find(salto)
        while i % 2:  # -1 también es impar: no hay más
            if i < 0:
                return -1
            i = datos.find(salto, i + 1)
        return i + 2

    def paso(self):
        """(líneas completas, línea a medias, tamaño, si queda más por leer, si el fichero ha empezado de nuevo)"""
        with abrir(self.ruta) as f:
            e = os.fstat(f.fileno())
            quien = (e.st_dev, e.st_ino)
            nuevo = self.id is not None and (quien != self.id or e.st_size < self.pos)
            lineas = []
            if nuevo:
                self.inicio = 0  # lo anterior estaba en el fichero que ya no está
                if self.cola:
                    lineas.append(self.cola)
                    self.cola = ""
            if nuevo or self.descodificador is None:
                if e.st_size == 0:
                    self.id, self.pos, self.descodificador = quien, 0, None
                    return lineas, "", 0, False, nuevo
                self._empezar(f, e.st_size, nuevo)
            self.id = quien
            if self.pos == e.st_size and not lineas:
                return [], self.cola.rstrip("\r"), e.st_size, False, nuevo
            f.seek(self.pos)
            datos = f.read(TROZO)
        self.pos += len(datos)
        if self.dudoso and not datos.isascii():
            self.dudoso = False
            self.nombre = codificacion(datos)
            self.descodificador = codecs.getincrementaldecoder(self.nombre)("replace")
        partes = (self.cola + self.descodificador.decode(datos)).split("\n")
        self.cola = partes.pop()
        lineas += [p[:-1] if p.endswith("\r") else p for p in partes]
        return lineas, self.cola.rstrip("\r"), e.st_size, self.pos < e.st_size, nuevo

    def _trozo(self, desde, cuanto):
        """Un trozo de la parte anterior; None si en esa ruta ya hay otro fichero."""
        with abrir(self.ruta) as f:
            e = os.fstat(f.fileno())
            if (e.st_dev, e.st_ino) != self.id or e.st_size < self.corte:
                return None
            f.seek(desde)
            return f.read(cuanto)

    def previo(self):
        """Las líneas que van justo antes de lo ya leído; None si ya no se pueden leer."""
        cuanto = TROZO
        while True:
            desde = max(0, self.inicio - cuanto) // 2 * 2
            datos = self._trozo(desde, self.inicio - desde)
            if datos is None:
                return None
            salta = self._tras_salto(datos) if desde else 0
            if 0 <= salta < len(datos):
                break
            if cuanto >= LINEA:  # una línea descomunal: se parte
                salta = 0
                break
            cuanto *= 4
        datos = datos[salta:]
        nombre = codificacion(datos) if self.dudoso and not datos.isascii() else self.nombre
        texto = datos.decode(nombre, "replace")
        self.inicio = desde + salta
        if self.inicio == 0:
            texto = texto.removeprefix("\ufeff")
        return [p[:-1] if p.endswith("\r") else p for p in texto.removesuffix("\n").split("\n")]

    def contar(self):
        """Cuenta otro trozo de la parte anterior; None si ya no se puede leer."""
        datos = self._trozo(self.contado, min(4 * TROZO, self.corte - self.contado))
        if datos is None:
            return None
        self.saltos += (datos.decode(self.nombre, "replace").count("\n") if self.nombre.startswith("utf-16")
                        else datos.count(b"\n"))
        self.contado += len(datos)
        return self.saltos


class Lector(QThread):
    leido = Signal(list, str, float)
    previo = Signal(list, int, float, bool)  # bloques de líneas anteriores, cuántas líneas, bytes sin leer aún, si sigue
    contadas = Signal(float)                 # líneas que hay antes de la primera que se leyó
    perdido = Signal()                       # lo anterior ya no se puede leer
    fallo = Signal(str)     # vacío = vuelve a estar disponible
    rotado = Signal()

    def __init__(self, ruta, cada):
        super().__init__()
        self.seguimiento = Seguimiento(ruta)
        self.cada = cada
        self.pausado = False
        self.oculto = False     # en otra pestaña basta con leer una vez por segundo
        self._fin = False
        self._faltan = 0        # trozos anteriores que se han pedido
        self._cerrojo = threading.Lock()
        self._resto = []        # líneas anteriores leídas que no llenan un bloque
        self._despertar = threading.Event()
        self._hueco = threading.Semaphore(2)  # trozos leídos que la ventana aún no ha recogido

    def ajustar(self, cada=None, pausado=None, oculto=None):
        if cada is not None:
            self.cada = cada
        if pausado is not None:
            self.pausado = pausado
        if oculto is not None:
            self.oculto = oculto
        self._despertar.set()

    def pedir_previo(self, trozos):
        """Lee hacia atrás otros tantos trozos; 0 para dejarlo."""
        with self._cerrojo:
            self._faltan = trozos
        self._despertar.set()

    def recogido(self):
        self._hueco.release()

    def parar(self):
        self._fin = True
        self._hueco.release()
        self._despertar.set()

    def run(self):
        fallando, tamano, cola, mas, toca = False, -1, "", False, 0.0
        while not self._fin:
            if not self.pausado and (mas or time.monotonic() >= toca):
                mas = False
                try:
                    lineas, parcial, n, mas, nuevo = self.seguimiento.paso()
                    if fallando:
                        fallando = False
                        self.fallo.emit("")
                    if nuevo:
                        self._faltan, self._resto = 0, []
                        self.rotado.emit()
                    if lineas or parcial != cola or n != tamano:
                        self._hueco.acquire()
                        self.leido.emit(lineas, parcial, n)
                        del lineas
                    tamano, cola = n, parcial
                except OSError as e:
                    if not fallando:
                        fallando = True
                        self.fallo.emit(str(e))
                toca = time.monotonic() + max(self.cada or AUTOMATICO, 1000 if self.oculto else 0) / 1000
            if mas and not self.pausado or self._atras():
                continue
            if self._despertar.wait(None if self.pausado else max(0, toca - time.monotonic())):
                self._despertar.clear()
                toca = 0.0

    def _atras(self):
        """Un poco de la parte anterior de un fichero grande: lo que se haya pedido y, si no, el recuento de líneas."""
        s = self.seguimiento
        if not s.inicio or not (self._faltan or s.contado < s.corte):
            return False
        try:
            if self._faltan:
                lineas = s.previo()
                if lineas is not None:
                    self._entregar(lineas)
            else:
                lineas = s.contar()
                if s.contado == s.corte:
                    self.contadas.emit(lineas)
            if lineas is None:
                s.inicio, self._faltan = 0, 0
                self.perdido.emit()
            return True
        except OSError:  # paso() ya avisa de que no está disponible; se podrá volver a pedir
            if self._faltan:
                self._faltan = 0
                self._hueco.acquire()
                self.previo.emit([], 0, s.inicio, False)
            return False

    def _entregar(self, lineas):
        """Pasa a la ventana bloques completos ya comprimidos, para que ella apenas trabaje."""
        s = self.seguimiento
        self._resto = lineas + self._resto
        sobran = len(self._resto) % BLOQUE if s.inicio else 0
        listas = self._resto[sobran:]
        corto = len(listas) % BLOQUE  # solo puede ser corto el primer bloque del fichero
        del self._resto[sobran:]
        bloques = [comprimir(listas[:corto])] if corto else []
        bloques += comprimir_bloques(listas[corto:])
        with self._cerrojo:
            if not s.inicio:
                self._faltan = 0
            elif listas:
                self._faltan = max(0, self._faltan - 1)
            sigue = self._faltan > 0
        self._hueco.acquire()
        self.previo.emit(bloques, len(listas), s.inicio, sigue)
