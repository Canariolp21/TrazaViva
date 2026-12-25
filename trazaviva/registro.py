"""Log propio de TrazaViva (Diagnóstico). Nunca guarda contenido de ficheros, búsquedas ni consultas."""
import time

from . import CARPETA
from .textos import t, variantes

RUTA = CARPETA / "log" / "app.log"
LIMITE = 5 * 1024 * 1024
activo = False
NIVELES = {v: n for n in ("ERROR", "AVISO", "INFO", "DETALLE") for v in variantes(n)}  # como sale en el log -> nivel


def nivel(linea):
    """Nivel de una línea del log, se escribiera en el idioma que se escribiera."""
    return NIVELES.get(linea[20:27].strip(), "")


def apuntar(nivel, texto):
    """Desactivado, solo se apuntan arranques y errores, y solo si la carpeta log ya existe."""
    if not activo and (nivel != "ERROR" or not RUTA.exists()):
        return
    escribir(nivel, texto)


def escribir(nivel, texto):
    try:
        RUTA.parent.mkdir(parents=True, exist_ok=True)
        if RUTA.exists() and RUTA.stat().st_size > LIMITE:
            RUTA.replace(RUTA.with_suffix(".log.1"))
        with RUTA.open("a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {t(nivel):<7} {' '.join(str(texto).split())}\n")
    except OSError:
        pass  # sin permiso de escritura junto al ejecutable


def arranque(texto):
    if activo or RUTA.exists():
        escribir("INFO", texto)
