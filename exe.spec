# Receta de PyInstaller; la usa generar_exe.bat. Con EXE_CARPETA=1 crea una carpeta en vez de un solo archivo.
import os
import re

from PyInstaller.utils.hooks import collect_all

# PyInstaller incluye solo estas partes de Qt, que TrazaViva no usa: PDF, red, QML, teclado en pantalla y 3D.
SOBRA = re.compile(r"(opengl32sw|(lib)?Qt6(Quick|Qml|Pdf|Network|VirtualKeyboard|OpenGL)\w*|qpdf)\b"
                   r"|plugins/(tls|networkinformation|generic|platforminputcontexts)/|/translations/", re.IGNORECASE)


def hace_falta(entrada):
    ruta = entrada[0].replace("\\", "/")
    return not ("PySide6" in ruta and SOBRA.search(ruta))


datos, binarios, ocultos = collect_all("frida")
a = Analysis(["main.py"], datas=datos + [("recursos", "recursos")], binaries=binarios, hiddenimports=ocultos,
             excludes=["PySide6.QtNetwork", "PySide6.QtQml", "PySide6.QtQuick", "PySide6.QtPdf", "PySide6.QtOpenGL", "tkinter"])
a.binaries = [x for x in a.binaries if hace_falta(x)]
a.datas = [x for x in a.datas if hace_falta(x)]
pyz = PYZ(a.pure)
opciones = dict(name="TrazaViva", console=False, icon="recursos/trazaviva.ico", version="version_exe.txt")
if os.environ.get("EXE_CARPETA"):
    COLLECT(EXE(pyz, a.scripts, exclude_binaries=True, **opciones), a.binaries, a.datas, name="TrazaViva")
else:
    EXE(pyz, a.scripts, a.binaries, a.datas, **opciones)
