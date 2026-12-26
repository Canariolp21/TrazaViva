# Receta de PyInstaller; la usan generar_exe.bat y generar_linux.sh. Con EXE_CARPETA=1 crea una carpeta en vez de un solo archivo.
import os
import re
import subprocess
import sys

from PyInstaller.utils.hooks import collect_all
from PyInstaller.utils.hooks.tcl_tk import tcltk_info

WINDOWS = sys.platform == "win32"
# PyInstaller incluye estas partes de Qt, que TrazaViva no usa: PDF, red, QML, teclado en pantalla, 3D e idiomas que no tiene.
SOBRA = r"(opengl32sw|(lib)?Qt6(Quick|Qml|Pdf|Network|VirtualKeyboard%s)\w*|qpdf)\b|/translations/(?!qtbase_(es|pt_BR)\.)" \
        r"|plugins/(tls|networkinformation|generic%s)/"
if WINDOWS:
    SOBRA %= ("|OpenGL", "|platforminputcontexts")
else:
    # En Linux, platforminputcontexts hace falta para escribir tildes.
    SOBRA %= ("|EglFS|Wayland(EglCompositor|Compositor)", "|egldeviceintegrations")
    SOBRA += r"|(libqgtk3|libqeglfs|libqlinuxfb|libqminimal\w*|libqvkkhrdisplay|libqvnc|libqtvirtualkeyboardplugin|libqpdf)\.so"
SOBRA = re.compile(SOBRA, re.IGNORECASE)
# Bibliotecas que tiene cualquier escritorio Linux: usar las suyas evita choques con sus controladores gráficos.
DEL_SISTEMA = re.compile(r"lib(stdc\+\+|gcc_s|X11|X11-xcb|xcb|Xau|Xdmcp|bsd|md|g(lib|thread|io|object|module)-2\.0|pcre2?(-8)?|ffi|fontconfig|freetype|expat|uuid"
                         r"|png16|brotli\w+|z|wayland-client|dbus-1|systemd|gcrypt|gpg-error|cap|lzma|lz4|zstd"
                         r"|mount|blkid|selinux|gbm|krb5(support)?|k5crypto|gssapi_krb5|keyutils|com_err)\.so")


def hace_falta(entrada):
    ruta = entrada[0].replace("\\", "/")
    if not WINDOWS and (DEL_SISTEMA.match(ruta) or ruta.startswith("recursos/agente")):
        return False
    return not (("PySide6" in ruta or not WINDOWS) and SOBRA.search(ruta))


datos, binarios, ocultos = collect_all("frida") if WINDOWS else ([], [], [])
a = Analysis(["main.py"], datas=datos + [("recursos", "recursos")], binaries=binarios, hiddenimports=ocultos,
             excludes=["PySide6.QtNetwork", "PySide6.QtQml", "PySide6.QtQuick", "PySide6.QtPdf", "PySide6.QtOpenGL", "tkinter"]
             + ([] if WINDOWS else ["frida", "_frida"]))
a.binaries = [x for x in a.binaries if hace_falta(x)]
a.datas = [x for x in a.datas if hace_falta(x)]
pyz = PYZ(a.pure)
opciones = dict(name="TrazaViva", console=False)
if WINDOWS:
    opciones.update(icon="recursos/trazaviva.ico", version="version_exe.txt")
# Ventana de carga: sale antes de que el .exe se descomprima, y main.py la cierra. Necesita Tcl/Tk, que viene con Python en Windows.
carga, carga_binarios = [], []
if WINDOWS and tcltk_info.available:
    imagen = os.path.join(SPECPATH, "build", "carga.png")
    subprocess.run([sys.executable, os.path.join(SPECPATH, "imagen_carga.py"), imagen], check=True)
    carga = Splash(imagen, binaries=a.binaries, datas=a.datas, always_on_top=False, center="active")
    carga_binarios = carga.binaries
if os.environ.get("EXE_CARPETA"):
    COLLECT(EXE(pyz, a.scripts, carga, exclude_binaries=True, **opciones), carga_binarios, a.binaries, a.datas, name="TrazaViva")
else:
    EXE(pyz, a.scripts, carga, carga_binarios, a.binaries, a.datas, **opciones)
