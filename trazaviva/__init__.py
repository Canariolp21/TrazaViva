"""TrazaViva: lector de ficheros en tiempo real."""
import os
import sys
from pathlib import Path

VERSION = "1.6"
HAY_ODBC = sys.platform == "win32"  # en Linux solo se leen ficheros: la parte de ODBC no se enseña
RAIZ = Path(__file__).resolve().parent.parent
# En el .exe, PyInstaller deja los recursos en sys._MEIPASS.
RECURSOS = Path(getattr(sys, "_MEIPASS", RAIZ)) / "recursos"
# Ahí se crea la carpeta log: junto al .exe (o en el proyecto) y, en el programa de Linux, en la carpeta del usuario.
if not getattr(sys, "frozen", False):
    CARPETA = RAIZ
elif sys.platform == "win32":
    CARPETA = Path(sys.executable).resolve().parent
else:
    CARPETA = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state") / "TrazaViva"
