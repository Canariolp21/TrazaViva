"""TrazaViva: lector de ficheros en tiempo real."""
import sys
from pathlib import Path

VERSION = "1.0"
RAIZ = Path(__file__).resolve().parent.parent
# En el .exe, PyInstaller deja los recursos en sys._MEIPASS.
RECURSOS = Path(getattr(sys, "_MEIPASS", RAIZ)) / "recursos"
# Carpeta del ejecutable (o del proyecto): ahí se crea la carpeta log.
CARPETA = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else RAIZ
