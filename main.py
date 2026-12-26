"""Arranque de TrazaViva. Uso: main.py [ficheros...]"""
import os
import sys
import traceback

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from trazaviva import HAY_ODBC, VERSION, registro
from trazaviva.ajustes import Ajustes
from trazaviva.estilo import traducir_qt
from trazaviva.textos import poner_idioma
from trazaviva.ventana import Ventana


def apuntar_fallo(tipo, valor, traza):
    registro.apuntar("ERROR", "".join(traceback.format_exception(tipo, valor, traza)))
    if sys.stderr:
        sys.__excepthook__(tipo, valor, traza)


def cerrar_ventana_de_carga():
    """La que enseña el .exe de Windows mientras se descomprime (ver exe.spec)."""
    if "_PYI_SPLASH_IPC" not in os.environ:  # sin empaquetar o en Linux no la hay
        return
    try:
        import pyi_splash
        pyi_splash.close()
    except (ImportError, RuntimeError, OSError):  # ya cerrada
        pass


def main():
    if sys.platform == "win32":  # icono propio en la barra de tareas
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("TrazaViva")
    portal = sys.platform == "linux" and "QT_QPA_PLATFORMTHEME" not in os.environ
    if portal:  # el cuadro de abrir ficheros del propio escritorio, si lo ofrece
        os.environ["QT_QPA_PLATFORMTHEME"] = "xdgdesktopportal"
    sys.excepthook = apuntar_fallo
    app = QApplication(sys.argv)
    if portal:  # los programas que abra TrazaViva no deben heredarlo
        del os.environ["QT_QPA_PLATFORMTHEME"]
    if sys.platform == "linux" and getattr(sys, "frozen", False):  # ni las bibliotecas que lleva dentro
        antes = os.environ.pop("LD_LIBRARY_PATH_ORIG", None)
        os.environ.pop("LD_LIBRARY_PATH", None)
        if antes:
            os.environ["LD_LIBRARY_PATH"] = antes
    app.setApplicationName("TrazaViva")
    app.setApplicationVersion(VERSION)
    app.setDesktopFileName("trazaviva")  # icono en la barra de Linux
    ajustes = Ajustes()
    poner_idioma(ajustes.idioma)
    traducir_qt(app)
    registro.activo = ajustes.log
    registro.arranque(f"TrazaViva {VERSION}")
    ventana = Ventana(ajustes)
    ventana.showMaximized()
    app.processEvents()  # que ya se vea la principal al quitar la de carga
    cerrar_ventana_de_carga()
    ventana.abrir_rutas([a for a in sys.argv[1:] if not a.startswith("--")])
    if "--comprobar" in sys.argv:  # abre, carga frida si hace falta y se cierra
        if HAY_ODBC:
            import frida
            frida.get_local_device()
        QTimer.singleShot(1500, ventana.close)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
