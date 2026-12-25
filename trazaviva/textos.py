"""Textos de la interfaz. La clave es el texto en español."""
import json

from . import RECURSOS

IDIOMAS = [("es", "Español"), ("en", "English"), ("pt", "Português")]
_textos = json.loads((RECURSOS / "textos.json").read_text(encoding="utf-8"))
_idioma = "es"


def poner_idioma(codigo):
    global _idioma
    _idioma = codigo if codigo in dict(IDIOMAS) else "es"


def idioma():
    return _idioma


def t(texto):
    return _textos.get(_idioma, {}).get(texto, texto)


def variantes(texto):
    """El texto en todos los idiomas."""
    return {texto, *(x.get(texto, texto) for x in _textos.values())}


def numero(n, decimales=0):
    s = f"{n:,.{decimales}f}"
    return s if _idioma == "en" else s.replace(",", " ").replace(".", ",").replace(" ", ".")


def contar(n, uno, varios):
    return numero(n) + (t(uno) if n == 1 else t(varios))


def segundos(ms):
    s = f"{ms / 1000:.3f}"
    return s if _idioma == "en" else s.replace(".", ",")


def tamano(n):
    return numero(n / 1024, 1) + " KB" if n < 1048576 else numero(n / 1048576, 1) + " MB"
