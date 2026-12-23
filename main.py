"""Arranque de TrazaViva. Uso: main.py [ficheros...]"""
import sys
import traceback

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from trazaviva import VERSION, registro
from trazaviva.ajustes import Ajustes
from trazaviva.textos import poner_idioma
from trazaviva.ventana import Ventana


def apuntar_fallo(tipo, valor, traza):
    registro.apuntar("ERROR", "".join(traceback.format_exception(tipo, valor, traza)))
    if sys.stderr:
        sys.__excepthook__(tipo, valor, traza)


def main():
    if sys.platform == "win32":  # icono propio en la barra de tareas
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("TrazaViva")
    sys.excepthook = apuntar_fallo
    app = QApplication(sys.argv)
    app.setApplicationName("TrazaViva")
    app.setApplicationVersion(VERSION)
    ajustes = Ajustes()
    poner_idioma(ajustes.idioma)
    registro.activo = ajustes.log
    registro.arranque(f"TrazaViva {VERSION}")
    ventana = Ventana(ajustes)
    ventana.showMaximized()
    ventana.abrir_rutas([a for a in sys.argv[1:] if not a.startswith("--")])
    if "--comprobar" in sys.argv:  # abre, carga frida y se cierra
        import frida
        frida.get_local_device()
        QTimer.singleShot(1500, ventana.close)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
