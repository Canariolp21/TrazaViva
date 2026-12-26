"""Preferencias que se recuerdan entre sesiones."""
import json
import os
from pathlib import Path

from PySide6.QtCore import QLocale

FICHERO = Path(os.environ.get("APPDATA") or os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "TrazaViva" / "ajustes.json"


class Ajustes:
    def __init__(self):
        sistema = QLocale.system().name()[:2]
        self.idioma = sistema if sistema in ("es", "en", "pt") else "es"
        self.oscuro = False
        self.letra = 11
        self.color = "#ffe14d"
        self.reglas = [{"texto": "error", "re": True, "color": "#ffb3ad", "linea": True, "activa": True}]
        self.lentas = 100       # ms; 0 = no marcar
        self.repetidas = 5      # seguidas; 0 = no marcar
        self.filtro = False     # el panel de filtro, a la vista
        self.log = False
        try:
            guardado = json.loads(FICHERO.read_text(encoding="utf-8"))
            for clave, valor in guardado.items():
                if clave in vars(self) and type(valor) is type(getattr(self, clave)):
                    setattr(self, clave, valor)
            self.reglas = [{"texto": str(r["texto"]), "re": bool(r["re"]), "color": str(r["color"]),
                            "linea": bool(r["linea"]), "activa": bool(r["activa"])} for r in self.reglas]
        except FileNotFoundError:
            pass
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            self.reglas = []

    def guardar(self):
        FICHERO.parent.mkdir(parents=True, exist_ok=True)
        nuevo = FICHERO.with_suffix(".tmp")
        nuevo.write_text(json.dumps(vars(self), ensure_ascii=False, indent=1), encoding="utf-8")
        nuevo.replace(FICHERO)
