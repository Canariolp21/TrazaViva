"""Colores, iconos y hoja de estilo (Windows 11, claro y oscuro)."""
from PySide6.QtCore import QByteArray, QLibraryInfo, Qt, QTranslator
from PySide6.QtGui import QColor, QIcon, QPainter, QPalette, QPixmap
from PySide6.QtSvg import QSvgRenderer

from . import RECURSOS
from .textos import idioma

CLARO = dict(franja="#e8eef7", fondo="#ffffff", suave="#f6f8fb", control="#fdfdfd", linea="#dfe3ea", borde="#868686",
             tinta="#1b1b1b", tenue="#5d5d5d", acento="#005fb8", error="#b3131f", fondo_error="#fde9eb",
             nueva="#dcecfb", fondo_rep="#ece4ff", rep="#5b2da8", fondo_lenta="#fff4ce", lenta="#7a4600")
OSCURO = dict(franja="#1c2027", fondo="#272727", suave="#202226", control="#343434", linea="#3d3f44", borde="#9a9a9a",
              tinta="#ffffff", tenue="#c5c5c5", acento="#60cdff", error="#ff99a4", fondo_error="#442726",
              nueva="#1f3d50", fondo_rep="#3b2f57", rep="#d3c2ff", fondo_lenta="#433519", lenta="#fce100")
PALETA = [("#ffe14d", "Amarillo"), ("#9be7c4", "Verde"), ("#b9d6ff", "Azul"), ("#f7b9e2", "Rosa"),
          ("#d3c2ff", "Violeta"), ("#8fe3ea", "Turquesa"), ("#d6e07a", "Lima"), ("#ffb3ad", "Rojo claro")]

_LINEA = 'fill="none" stroke="{c}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"'
ICONOS = {
    "abrir": f'<g {_LINEA}><path d="M9 3v12M3 9h12"/></g>',
    "odbc": f'<g {_LINEA}><ellipse cx="9" cy="4.5" rx="5.8" ry="2.5"/><path d="M3.2 4.5v9c0 1.4 2.6 2.5 5.8 2.5s5.8-1.1 5.8-2.5v-9M3.2 9c0 1.4 2.6 2.5 5.8 2.5s5.8-1.1 5.8-2.5"/></g>',
    "idioma": f'<g {_LINEA}><circle cx="9" cy="9" r="7.2"/><ellipse cx="9" cy="9" rx="3.2" ry="7.2"/><path d="M1.8 9h14.4M2.9 5.3h12.2M2.9 12.7h12.2"/></g>',
    "tema": f'<g {_LINEA}><circle cx="9" cy="9" r="7"/></g><path d="M9 2a7 7 0 010 14z" fill="{{c}}"/>',
    "lupa": f'<g {_LINEA}><circle cx="7.5" cy="7.5" r="5"/><path d="M11.5 11.5l4.5 4.5"/></g>',
    "sube": f'<g {_LINEA}><path d="M4 11.5l5-5 5 5"/></g>',
    "baja": f'<g {_LINEA}><path d="M4 6.5l5 5 5-5"/></g>',
    "cerrar": f'<g {_LINEA}><path d="M5 5l8 8M13 5l-8 8"/></g>',
    "pausa": f'<g {_LINEA}><path d="M6.5 4v10M11.5 4v10"/></g>',
    "sigue": '<path d="M5.5 3.5v11l9-5.5z" fill="{c}"/>',
    "filtro": f'<g {_LINEA}><path d="M2.5 3.5h13l-5 6v5l-3 1.5v-6.5z"/></g>',
    "reglas": '<rect x="2" y="3" width="14" height="3.4" fill="#e0b400"/><rect x="2" y="7.4" width="14" height="3.4" fill="#4fc08d"/><rect x="2" y="11.8" width="14" height="3.4" fill="#6ba3f5"/>',
}


def icono(nombre, color):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 18 18">{ICONOS[nombre].format(c=color)}</svg>'
    pix = QPixmap(54, 54)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    QSvgRenderer(QByteArray(svg.encode())).render(p)
    p.end()
    return QIcon(pix)


def muestra(color):
    pix = QPixmap(18, 18)
    pix.fill(QColor(color))
    return QIcon(pix)


def icono_app():
    return QIcon(str(RECURSOS / "trazaviva.ico"))


def tinta_sobre(color):
    """Texto negro o blanco, el que mejor se lea sobre ese color."""
    c = QColor(color)
    canal = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in (c.redF(), c.greenF(), c.blueF())]
    return "#1b1b1b" if .2126 * canal[0] + .7152 * canal[1] + .0722 * canal[2] > .2 else "#ffffff"


def traducir_qt(app):
    """Textos propios de Qt: los menús de los campos, el selector de color y, en Linux, el cuadro de abrir."""
    if viejo := getattr(app, "traductor", None):
        app.removeTranslator(viejo)
    app.traductor = QTranslator(app)
    fichero = {"es": "qtbase_es", "pt": "qtbase_pt_BR"}.get(idioma())  # Qt no trae el portugués de Portugal
    if fichero and app.traductor.load(fichero, QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)):
        app.installTranslator(app.traductor)


def aplicar(app, oscuro):
    c = OSCURO if oscuro else CLARO
    app.setStyle("Fusion")
    p = QPalette()
    R = QPalette.ColorRole
    for rol, nombre in ((R.Window, "fondo"), (R.Base, "fondo"), (R.AlternateBase, "suave"), (R.Button, "control"),
                        (R.WindowText, "tinta"), (R.Text, "tinta"), (R.ButtonText, "tinta"), (R.ToolTipBase, "control"),
                        (R.ToolTipText, "tinta"), (R.Highlight, "acento"), (R.HighlightedText, "fondo"),
                        (R.PlaceholderText, "tenue"), (R.Link, "acento")):
        p.setColor(rol, QColor(c[nombre]))
    for rol in (R.WindowText, R.Text, R.ButtonText):
        p.setColor(QPalette.ColorGroup.Disabled, rol, QColor(c["borde"]))
    app.setPalette(p)
    app.setStyleSheet("""
* { font-family: "Segoe UI Variable Text", "Segoe UI", "Inter", sans-serif; font-size: 10pt; }
QToolTip { background: %(control)s; color: %(tinta)s; border: 1px solid %(linea)s; padding: 4px; }
#franja { background: %(franja)s; }
#pie, #marcas { background: %(suave)s; border-top: 1px solid %(linea)s; }
#pie { background: %(franja)s; }
#titulo_filtro { background: %(suave)s; border-top: 1px solid %(linea)s; border-bottom: 1px solid %(linea)s; }
QSplitter::handle { background: %(linea)s; }
#detalle { background: %(suave)s; border-top: 1px solid %(linea)s; }
QPushButton, QToolButton, QComboBox { background: %(control)s; border: 1px solid %(linea)s; border-radius: 4px; padding: 5px 12px; color: %(tinta)s; }
QToolButton { padding: 5px 7px; }
QPushButton:hover, QToolButton:hover, QComboBox:hover { background: %(nueva)s; }
QPushButton:focus, QToolButton:focus, QComboBox:focus { border: 1px solid %(tinta)s; }
QPushButton:disabled, QToolButton:disabled { color: %(borde)s; }
QPushButton[principal="true"], QToolButton:checked { background: %(acento)s; color: %(fondo)s; border-color: %(acento)s; }
QPushButton[principal="true"]:disabled { background: %(linea)s; color: %(tenue)s; border-color: %(linea)s; }
#franja QToolButton, QToolButton[plano="true"] { background: transparent; border: 1px solid transparent; }
#franja QToolButton:hover, QToolButton[plano="true"]:hover { background: %(nueva)s; }
#franja QToolButton:focus, QToolButton[plano="true"]:focus { border-color: %(tinta)s; }
QComboBox { padding-right: 26px; }
QComboBox::drop-down { border: 0; width: 24px; }
QComboBox::down-arrow { image: url(%(flecha)s); width: 12px; height: 12px; }
QComboBox QAbstractItemView { background: %(fondo)s; border: 1px solid %(linea)s; selection-background-color: %(nueva)s; selection-color: %(tinta)s; }
QToolButton::menu-indicator { image: none; }
QLineEdit, QPlainTextEdit, QTableWidget { background: %(fondo)s; border: 1px solid %(linea)s; border-radius: 4px; padding: 5px 8px; color: %(tinta)s; selection-background-color: %(acento)s; selection-color: %(fondo)s; }
QLineEdit:focus { border-bottom: 2px solid %(acento)s; }
QLineEdit[malo="true"] { border: 1px solid %(error)s; }
#buscador { font-size: 11pt; padding: 7px 10px; }
QTableWidget { padding: 0; gridline-color: %(linea)s; }
QTableWidget::item { padding: 4px 8px; }
QTableWidget::item:selected { background: %(nueva)s; color: %(tinta)s; }
QHeaderView::section { background: %(suave)s; color: %(tenue)s; border: 0; border-bottom: 1px solid %(linea)s; padding: 6px 8px; }
QTabBar { background: transparent; }
QTabBar::tab { background: transparent; color: %(tenue)s; padding: 8px 8px 8px 14px; border: 0; border-top-left-radius: 8px; border-top-right-radius: 8px; }
QTabBar::tab:selected { background: %(fondo)s; color: %(tinta)s; font-weight: 600; }
QTabBar::tab:hover:!selected { background: %(nueva)s; }
QMenu { background: %(fondo)s; border: 1px solid %(linea)s; padding: 4px; }
QMenu::item { padding: 7px 24px 7px 12px; border-radius: 4px; }
QMenu::item:selected { background: %(nueva)s; color: %(tinta)s; }
QMenu::icon { padding-left: 8px; }
QAbstractScrollArea::corner { background: %(fondo)s; border: 0; }
QScrollBar { background: transparent; }
QScrollBar:vertical { width: 12px; } QScrollBar:horizontal { height: 12px; }
QScrollBar::handle { background: %(borde)s; border-radius: 4px; margin: 2px; min-height: 28px; min-width: 28px; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
QLabel[tenue="true"] { color: %(tenue)s; }
QLabel[titulo="true"] { font-size: 14pt; font-weight: 600; }
QLabel[fuerte="true"] { font-weight: 600; }
QLabel[mal="true"] { color: %(error)s; background: %(fondo_error)s; border-radius: 4px; padding: 6px 8px; }
QLabel[aviso="true"] { color: %(lenta)s; background: %(fondo_lenta)s; border-radius: 6px; padding: 8px 12px; }
#tarjeta, #segmento, #log { background: %(suave)s; border: 1px solid %(linea)s; border-radius: 8px; }
#segmento QToolButton { background: transparent; border: 1px solid transparent; padding: 5px 12px; }
#segmento QToolButton:hover { background: %(nueva)s; }
#segmento QToolButton:checked { background: %(fondo)s; color: %(acento)s; border-color: %(linea)s; font-weight: 600; }
#segmento QToolButton:focus { border-color: %(tinta)s; }
#ruta, #ruta:focus { background: transparent; border: 0; padding: 0; color: %(tenue)s; }
QPushButton#lentas { background: %(fondo_lenta)s; color: %(lenta)s; border: 0; font-weight: 600; }
QPushButton#repetidas { background: %(fondo_rep)s; color: %(rep)s; border: 0; font-weight: 600; }
""" % {**c, "flecha": (RECURSOS / ("flecha-oscuro.svg" if oscuro else "flecha-claro.svg")).as_posix()})
    return c
