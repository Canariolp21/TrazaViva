"""Dibuja la ventana de carga del .exe: el icono, el nombre y la versión. La usa exe.spec. Uso: imagen_carga.py SALIDA.png"""
import sys
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QFontMetricsF, QGuiApplication, QImage, QLinearGradient, QPainter
from PySide6.QtSvg import QSvgRenderer

from trazaviva import RECURSOS, VERSION

ANCHO, ALTO, ICONO = 480, 200, 88


def fuente(px, peso):
    familias = QFontDatabase.families()
    f = QFont(next((x for x in ("Segoe UI", "Inter", "DejaVu Sans") if x in familias), "sans-serif"))
    f.setPixelSize(px)
    f.setWeight(peso)
    return f


def dibujar(salida):
    app = QGuiApplication.instance() or QGuiApplication([])
    imagen = QImage(ANCHO, ALTO, QImage.Format.Format_RGB32)
    p = QPainter(imagen)
    p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing)
    fondo = QLinearGradient(0, 0, ANCHO, ALTO)
    for sitio, color in ((0, "#062a52"), (.7, "#005fb8"), (1, "#0a74d6")):
        fondo.setColorAt(sitio, QColor(color))
    p.fillRect(imagen.rect(), fondo)
    nombre, version = fuente(46, QFont.Weight.Bold), fuente(19, QFont.Weight.Normal)
    letras = QFontMetricsF(nombre).horizontalAdvance("TrazaViva")
    x = (ANCHO - ICONO - 22 - letras) / 2
    QSvgRenderer(str(RECURSOS / "trazaviva.svg")).render(p, QRectF(x, (ALTO - ICONO) / 2, ICONO, ICONO))
    x += ICONO + 22
    p.setPen(Qt.GlobalColor.white)
    p.setFont(nombre)
    p.drawText(QPointF(x, ALTO / 2 + 6), "TrazaViva")
    p.setPen(QColor("#cfe3fa"))
    p.setFont(version)
    p.drawText(QPointF(x + 2, ALTO / 2 + 36), VERSION)
    p.end()
    Path(salida).parent.mkdir(parents=True, exist_ok=True)
    if not imagen.save(str(salida)):
        raise OSError(f"no se ha podido guardar {salida}")
    del app


if __name__ == "__main__":
    dibujar(sys.argv[1])
