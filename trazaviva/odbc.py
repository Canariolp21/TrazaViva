"""Aplicaciones que usan ODBC y seguimiento en vivo de lo que hacen."""
import collections
import json
import os
import re
import sys
import threading
import time

from PySide6.QtCore import QThread, Signal

from . import RECURSOS, registro
from .llamadas import Interprete
from .textos import t

MODULO = "odbc32.dll"
BUSCAR_NUEVAS = 15  # segundos entre búsquedas de aplicaciones nuevas, en «Todas las aplicaciones»
CONTROLADORES = {  # módulo cargado -> nombre que se enseña
    "msodbcsql18.dll": "ODBC Driver 18 for SQL Server", "msodbcsql17.dll": "ODBC Driver 17 for SQL Server",
    "msodbcsql13.dll": "ODBC Driver 13 for SQL Server", "msodbcsql11.dll": "ODBC Driver 11 for SQL Server",
    "sqlncli11.dll": "SQL Server Native Client 11.0", "sqlncli10.dll": "SQL Server Native Client 10.0",
    "sqlsrv32.dll": "SQL Server", "sqora32.dll": "Oracle", "msorcl32.dll": "Microsoft ODBC for Oracle",
    "psqlodbc35w.dll": "PostgreSQL Unicode", "psqlodbc30a.dll": "PostgreSQL ANSI",
    "odbcjt32.dll": "Microsoft Access / Text", "aceodbc.dll": "Microsoft Access / Excel", "myodbc8w.dll": "MySQL",
}
Aplicacion = collections.namedtuple("Aplicacion", "pid nombre bits controlador")


def sin_clave(texto):
    """Oculta la contraseña de una cadena de conexión."""
    return re.sub(r"(?i)\b(pwd|password)\s*=\s*(\{[^}]*\}?|[^;]*)", r"\1=***", texto)


def aplicaciones():
    """Procesos accesibles, de 32 y 64 bits, que tienen cargado odbc32.dll."""
    if sys.platform != "win32":
        return []
    import ctypes
    from ctypes import wintypes as w

    class Proceso(ctypes.Structure):
        _fields_ = [("dwSize", w.DWORD), ("cntUsage", w.DWORD), ("pid", w.DWORD),
                    ("heap", ctypes.c_size_t), ("modulo", w.DWORD), ("hilos", w.DWORD),
                    ("padre", w.DWORD), ("prioridad", w.LONG), ("flags", w.DWORD),
                    ("nombre", w.WCHAR * 260)]

    class Modulo(ctypes.Structure):
        _fields_ = [("dwSize", w.DWORD), ("id", w.DWORD), ("pid", w.DWORD), ("g", w.DWORD),
                    ("p", w.DWORD), ("base", ctypes.c_void_p), ("tam", w.DWORD),
                    ("h", w.HMODULE), ("nombre", w.WCHAR * 256), ("ruta", w.WCHAR * 260)]

    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateToolhelp32Snapshot.restype = w.HANDLE
    k.CreateToolhelp32Snapshot.argtypes = [w.DWORD, w.DWORD]
    k.CloseHandle.argtypes = [w.HANDLE]
    k.OpenProcess.restype = w.HANDLE
    k.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
    k.IsWow64Process.argtypes = [w.HANDLE, ctypes.POINTER(w.BOOL)]
    for f, tipo in (("Process32FirstW", Proceso), ("Process32NextW", Proceso),
                    ("Module32FirstW", Modulo), ("Module32NextW", Modulo)):
        getattr(k, f).argtypes = [w.HANDLE, ctypes.POINTER(tipo)]

    def recorrer(que, pid, tipo, primero, siguiente):
        s = k.CreateToolhelp32Snapshot(que, pid)
        if s in (None, ctypes.c_void_p(-1).value):
            return  # sin permiso sobre ese proceso
        try:
            x = tipo(dwSize=ctypes.sizeof(tipo))
            hay = primero(s, ctypes.byref(x))
            while hay:
                yield x
                hay = siguiente(s, ctypes.byref(x))
        finally:
            k.CloseHandle(s)

    def bits(pid):
        h = k.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return 0
        try:
            wow = w.BOOL()
            return (32 if wow.value else 64) if k.IsWow64Process(h, ctypes.byref(wow)) else 0
        finally:
            k.CloseHandle(h)

    lista = []
    for pid, nombre in [(p.pid, p.nombre) for p in recorrer(
            0x2, 0, Proceso, k.Process32FirstW, k.Process32NextW) if p.pid and p.pid != os.getpid()]:
        modulos = {m.nombre.lower() for m in recorrer(0x18, pid, Modulo, k.Module32FirstW, k.Module32NextW)}
        if MODULO in modulos:
            lista.append(Aplicacion(pid, nombre, bits(pid), ", ".join(
                n for d, n in CONTROLADORES.items() if d in modulos)))
    return sorted(lista, key=lambda a: a.nombre.lower())


class Buscador(QThread):
    """Busca las aplicaciones en segundo plano."""
    listo = Signal(list)

    def run(self):
        try:
            self.listo.emit(aplicaciones())
        except Exception as e:  # noqa: BLE001 - se apunta y la lista queda vacía
            registro.apuntar("ERROR", t("Lista ODBC: ") + f"{type(e).__name__}: {e}")
            self.listo.emit([])


class SeguidorODBC(QThread):
    """Se engancha a una aplicación, o a todas, y deja sus llamadas en `pendientes`."""
    estado = Signal(str, str)   # texto en español, sin traducir, y lo que va en su hueco

    def __init__(self, apps, todas=False, modulo=MODULO):
        super().__init__()
        self.apps, self.todas, self.modulo = list(apps), todas, modulo
        self.pendientes = collections.deque()
        self.sesiones = {}
        self.fallidas = set()
        self._fin = False
        self._despertar = threading.Event()  # parar, o una aplicación que se cierra
        self._cerradas = collections.deque()

    def tomar(self):
        lote = []
        while self.pendientes:
            lote.append(self.pendientes.popleft())
        return lote

    def parar(self):
        self._fin = True
        self._despertar.set()

    def _mensaje(self, app, guion, listo):
        interprete = Interprete()

        def recibir(m, datos):
            if m["type"] != "send":
                registro.apuntar("ERROR", f"ODBC {app.nombre}: {m.get('description')}")
                listo.setdefault("fallo", str(m.get("description")))
                listo["ya"].set()
                return
            m = m["payload"]
            if "listo" in m:
                interprete.ansi = m["ansi"]
                registro.apuntar("INFO", f"ODBC {app.nombre} (PID {app.pid}, {app.bits} bits): {m['listo']}" + t(" funciones"))
                listo["ya"].set()
                return
            llamadas = interprete.procesar(datos or b"")
            if m["perdidas"]:
                registro.apuntar("ERROR", f"ODBC {app.nombre}: {m['perdidas']}" + t(" anotaciones perdidas"))
                interprete.sentencias.clear()  # lo que se sabía de cada sentencia puede haber cambiado
            for d in llamadas:
                d.update(pid=app.pid, app=app.nombre)
                if "fn" in d:
                    d["hora"] = time.strftime("%H:%M:%S", time.localtime(d["t"] / 1000)) + f".{d['t'] % 1000:03d}"
                    d.update(n=None, cols=(), filas=b"")
                    if d["fn"].endswith("Connect"):
                        d["info"] = sin_clave(d["info"])
                self.pendientes.append(d)
            if not guion.is_destroyed:
                guion.post({"type": "sigue"})
        return recibir

    def _enganchar(self, app):
        import frida
        try:
            s = frida.attach(app.pid)
            s.on("detached", lambda *_: (self._cerradas.append(app.pid), self._despertar.set()))
            js, c = ((RECURSOS / f).read_text(encoding="utf-8") for f in ("agente.js", "agente.c"))
            g = s.create_script(js.replace("MODULO", repr(self.modulo), 1).replace("CODIGO_C", json.dumps(c), 1))
            listo = {"ya": threading.Event()}
            g.on("message", self._mensaje(app, g, listo))
            g.load()
            listo["ya"].wait(10)
            if "fallo" in listo:
                s.detach()
                raise RuntimeError(listo["fallo"])
            self.sesiones[app.pid] = (s, g)
            return None
        except frida.PermissionDeniedError:
            fallo = ("Windows no deja conectarse a esta aplicación. Prueba a abrir TrazaViva como administrador.", "")
        except frida.ProcessNotFoundError:
            fallo = ("La aplicación se ha cerrado", "")
        except Exception as e:  # noqa: BLE001 - frida lanza muchos tipos distintos
            fallo = ("No se ha podido conectar: ", str(e))
        self.fallidas.add(app.pid)
        registro.apuntar("ERROR", f"ODBC {app.nombre} (PID {app.pid}): {t(fallo[0])}{fallo[1]}")
        return fallo

    def _contar(self):
        n = len(self.sesiones)
        self.estado.emit("Conectado: 1 aplicación" if n == 1 else "Conectado: {} aplicaciones", str(n))

    def run(self):
        self.estado.emit("Conectando…", "")
        fallo = ("", "")
        for app in self.apps:
            if self._fin:
                break
            fallo = self._enganchar(app) or fallo
        if self.sesiones:
            self._contar()
        elif not self.todas:
            self.estado.emit(*fallo)
            return
        proxima = time.monotonic() + BUSCAR_NUEVAS
        while not self._fin:
            self._despertar.wait(max(0.1, proxima - time.monotonic()) if self.todas else None)
            self._despertar.clear()
            if self._fin:
                break
            cambio = False
            while self._cerradas:
                cambio = self.sesiones.pop(self._cerradas.popleft(), None) is not None or cambio
            if not self.todas and not self.sesiones:
                self.estado.emit("La aplicación se ha cerrado", "")
                return
            if self.todas and time.monotonic() > proxima:  # aplicaciones abiertas después
                for app in aplicaciones():
                    if app.pid not in self.sesiones and app.pid not in self.fallidas:
                        cambio = not self._enganchar(app) or cambio
                proxima = time.monotonic() + BUSCAR_NUEVAS
            if cambio:
                self._contar()
        for s, g in self.sesiones.values():
            try:
                g.unload()
                s.detach()
            except Exception:  # noqa: BLE001 - la aplicación puede haberse cerrado
                pass
