"""Hilo que lee un fichero de texto y avisa de cada línea nueva."""
import codecs
import os
import sys
import threading

from PySide6.QtCore import QThread, Signal

TROZO = 1024 * 1024
MAXIMO = 300 * 1024 * 1024  # de un fichero mayor solo se lee el final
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
    """Lectura incremental, sin hilos: cada paso() devuelve lo que se ha escrito desde el anterior."""

    def __init__(self, ruta, maximo=MAXIMO):
        self.ruta, self.maximo = ruta, maximo
        self.id = None
        self.pos = 0
        self.cola = ""
        self.descodificador = None
        self.recortado = False

    def _empezar(self, f, tamano):
        muestra = f.read(65536)
        nombre = codificacion(muestra)
        self.pos = 0
        self.saltar = False
        if tamano > self.maximo:
            self.recortado = self.saltar = True
            self.pos = (tamano - self.maximo) // 2 * 2
            if nombre == "utf-16":
                nombre = "utf-16-be" if muestra.startswith(codecs.BOM_UTF16_BE) else "utf-16-le"
        # Un fichero ASCII puede recibir más tarde texto que no sea UTF-8.
        self.dudoso = nombre == "utf-8" and muestra.isascii()
        self.descodificador = codecs.getincrementaldecoder(nombre)("replace")

    def paso(self):
        """(líneas completas, línea a medias, tamaño, si queda más por leer, si el fichero ha empezado de nuevo)"""
        with abrir(self.ruta) as f:
            e = os.fstat(f.fileno())
            quien = (e.st_dev, e.st_ino)
            nuevo = self.id is not None and (quien != self.id or e.st_size < self.pos)
            lineas = []
            if nuevo and self.cola:
                lineas.append(self.cola)
                self.cola = ""
            if nuevo or self.descodificador is None:
                if e.st_size == 0:
                    self.id, self.pos, self.descodificador = quien, 0, None
                    return lineas, "", 0, False, nuevo
                self._empezar(f, e.st_size)
            self.id = quien
            if self.pos == e.st_size and not lineas:
                return [], self.cola.rstrip("\r"), e.st_size, False, nuevo
            f.seek(self.pos)
            datos = f.read(TROZO)
        self.pos += len(datos)
        if self.dudoso and not datos.isascii():
            self.dudoso = False
            self.descodificador = codecs.getincrementaldecoder(codificacion(datos))("replace")
        partes = (self.cola + self.descodificador.decode(datos)).split("\n")
        self.cola = partes.pop()
        if self.saltar and partes:
            partes.pop(0)  # la primera línea está cortada
            self.saltar = False
        lineas += [p[:-1] if p.endswith("\r") else p for p in partes]
        return lineas, self.cola.rstrip("\r"), e.st_size, self.pos < e.st_size, nuevo


class Lector(QThread):
    leido = Signal(list, str, float)
    fallo = Signal(str)     # vacío = vuelve a estar disponible
    rotado = Signal()

    def __init__(self, ruta, cada):
        super().__init__()
        self.seguimiento = Seguimiento(ruta)
        self.cada = cada
        self.pausado = False
        self.oculto = False     # en otra pestaña basta con leer una vez por segundo
        self._fin = False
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

    def recogido(self):
        self._hueco.release()

    def parar(self):
        self._fin = True
        self._hueco.release()
        self._despertar.set()

    def run(self):
        fallando, tamano, cola = False, -1, ""
        while not self._fin:
            mas = False
            if not self.pausado:
                try:
                    lineas, parcial, n, mas, nuevo = self.seguimiento.paso()
                    if fallando:
                        fallando = False
                        self.fallo.emit("")
                    if nuevo:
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
            if not mas:
                espera = max(self.cada or AUTOMATICO, 1000 if self.oculto else 0) / 1000
                self._despertar.wait(None if self.pausado else espera)
                self._despertar.clear()
