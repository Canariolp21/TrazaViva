"""Ventana principal."""
import bisect
import ctypes
import gc
import os
import sys
import time
from pathlib import Path

from PySide6.QtCore import QEvent, QPoint, Qt, QTimer
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (QApplication, QComboBox, QFileDialog, QFrame, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
                               QMainWindow, QMenu, QMessageBox, QPlainTextEdit, QPushButton, QSizePolicy, QSplitter, QStackedWidget,
                               QTableWidget, QTableWidgetItem, QTabBar, QToolButton, QVBoxLayout, QWidget)

from . import HAY_ODBC, VERSION, registro
from .dialogos import (DialogoAyuda, DialogoDiagnostico, DialogoGuardar, DialogoODBC, DialogoReglas, boton,
                       etiqueta, fila)
from .documento import Documento, Filtrado, cabecera_odbc, compilar, encaja, filas_de
from .estilo import aplicar, icono, icono_app, tinta_sobre, traducir_qt
from .lector import AUTOMATICO, Lector
from .odbc import SeguidorODBC
from .textos import IDIOMAS, contar, idioma, numero, poner_idioma, segundos, t, tamano
from .vista import Vista, VistaFiltro

REFRESCOS = [(0, "Automático"), (250, "0,25 segundos"), (500, "0,5 segundos"), (750, "0,75 segundos"),
             (1000, "1 segundo"), (1500, "1,5 segundos"), (2000, "2 segundos"), (2500, "2,5 segundos"),
             (3000, "3 segundos"), (3500, "3,5 segundos"), (4000, "4 segundos"), (4500, "4,5 segundos"),
             (5000, "5 segundos")]
PREVIOS = 8  # trozos de 1 MB que se cargan cada vez que se sube hasta arriba
LENTAS = [(0, "No marcar"), (50, "desde 0,05 s"), (100, "desde 0,1 s"), (250, "desde 0,25 s"), (500, "desde 0,5 s"),
          (1000, "desde 1 s"), (2000, "desde 2 s"), (5000, "desde 5 s")]
REPETIDAS = [(0, "No marcar"), (3, "desde 3 seguidas"), (5, "desde 5 seguidas"), (10, "desde 10 seguidas"),
             (20, "desde 20 seguidas"), (50, "desde 50 seguidas")]

TITULO = f"TrazaViva {VERSION}"


def soltar_memoria():
    """Devuelve ya al sistema la memoria de una pestaña cerrada."""
    gc.collect()
    if sys.platform == "linux":  # Windows lo hace solo
        try:
            ctypes.CDLL(None).malloc_trim(0)
        except (OSError, AttributeError):
            pass


class Pestanas(QTabBar):
    """La rueda desplaza la fila de pestañas en vez de cambiar de pestaña."""

    def wheelEvent(self, e):
        flechas = [b for b in self.findChildren(QToolButton) if b.arrowType() != Qt.ArrowType.NoArrow and b.isVisible()]
        paso = e.angleDelta().y() or e.angleDelta().x()
        if len(flechas) == 2 and paso:
            flechas[0 if paso > 0 else 1].click()
        e.accept()

    def no_caben(self):
        return self.count() > 1 and sum(self.tabRect(i).width() for i in range(self.count())) > self.width()


class DesplegableArriba(QComboBox):
    """La lista se abre por encima y no se sale de la ventana: es para el pie, donde debajo no hay sitio."""

    def __init__(self, **k):
        super().__init__(**k)
        self.view().window().installEventFilter(self)

    def showPopup(self):
        animada = QApplication.isEffectEnabled(Qt.UIEffect.UI_AnimateCombo)
        QApplication.setEffectEnabled(Qt.UIEffect.UI_AnimateCombo, False)  # la animaría en su sitio de siempre
        super().showPopup()
        QApplication.setEffectEnabled(Qt.UIEffect.UI_AnimateCombo, animada)

    def eventFilter(self, lista, e):
        if e.type() == QEvent.Type.Show:  # llega antes de que la lista se vea
            alto = min(lista.height(), self.mapTo(self.window(), QPoint(0, 0)).y())
            esquina = self.mapToGlobal(QPoint(0, 0))
            lista.setGeometry(esquina.x(), esquina.y() - alto, lista.width(), alto)
        return super().eventFilter(lista, e)


def desplegable(opciones, valor, nombre, accion, clase=QComboBox):
    c = clase(accessibleName=nombre, toolTip=nombre)
    c.setMaxVisibleItems(len(opciones))  # la lista entera, sin desplazarla
    for dato, texto in opciones:
        c.addItem(t(texto), dato)
    c.setCurrentIndex(max(0, c.findData(valor)))
    c.currentIndexChanged.connect(lambda _: accion(c.currentData()))
    return c


class Ventana(QMainWindow):
    def __init__(self, ajustes):
        super().__init__()
        self.aj = ajustes
        self.docs, self.doc = [], None
        self.parados = []  # hilos que terminan por su cuenta
        self.rx = None
        self.setWindowTitle(TITULO)
        self.setWindowIcon(icono_app())
        self.resize(1200, 760)
        self.setMinimumSize(760, 460)
        self.setAcceptDrops(True)
        self.compilar_reglas()
        self.ayuda = None
        self.sueltas = {}  # Diagnóstico: no bloquea la ventana principal
        self.al_dia = True
        self.reparto = None     # alturas de la traza y del panel de filtro
        self.filtro_pintado = 0.0
        self.contado = (None, 0.0, False)  # qué recuento se enseña, desde cuándo y si pone «Buscando…»
        # Al abrir un fichero llegan muchos trozos seguidos: se repinta como mucho diez veces por segundo.
        self.repintado = 0.0
        self.repintar = QTimer(self, singleShot=True, interval=100, timeout=self.repinta)
        self.recontar = QTimer(self, singleShot=True, timeout=self.pintar)
        # Las búsquedas largas avanzan a trozos de pocos milisegundos entre un repintado y otro.
        self.seguido = QTimer(self, singleShot=True, interval=5, timeout=self.seguir_buscando)
        self.construir()
        for tecla, accion in (("Ctrl+O", self.abrir), ("Ctrl+F", self.ir_a_buscar), ("Ctrl+W", lambda: self.cerrar(self.doc)),
                              ("Ctrl+S", self.guardar), ("F3", lambda: self.paso(1)), ("Shift+F3", lambda: self.paso(-1)),
                              ("Ctrl+Shift+W", self.diagnostico), ("Ctrl+Tab", lambda: self.girar(1)),
                              ("Ctrl+Shift+Tab", lambda: self.girar(-1))):
            QShortcut(QKeySequence(tecla), self, activated=accion)
        self.reloj = QTimer(self, interval=100, timeout=self.latido)  # solo en marcha si hay pestañas ODBC

    # --- construcción: se repite entera al cambiar de idioma o de tema ---
    def construir(self):
        self.setUpdatesEnabled(False)  # que no se vea a medio hacer: se pinta de una vez, al final
        texto = self.buscador.text() if hasattr(self, "buscador") else ""
        es_re = self.boton_re.isChecked() if hasattr(self, "boton_re") else True
        if self.ayuda:
            self.ayuda.close()
            self.ayuda.deleteLater()  # ahora mismo: tiene muchas piezas y retrasaría el cambio de tema
            QApplication.sendPostedEvents(self.ayuda, QEvent.Type.DeferredDelete)
            self.ayuda = None
        if hasattr(self, "zona") and self.panel.isVisible():
            self.reparto = self.zona.sizes()
        abiertas = [(clase, dlg.isMaximized(), dlg.geometry(), dlg.estado()) for clase, dlg in self.sueltas.items()]
        self.cerrar_sueltas()
        self.c = aplicar(QApplication.instance(), self.aj.oscuro)
        centro = QWidget(focusPolicy=Qt.FocusPolicy.ClickFocus)
        caja = QVBoxLayout(centro)
        caja.setContentsMargins(0, 0, 0, 0)
        caja.setSpacing(0)
        caja.addWidget(self._franja())
        self.paginas = QStackedWidget()
        self.paginas.addWidget(self._vacia())
        self.paginas.addWidget(self._contenido(texto, es_re))
        caja.addWidget(self.paginas, 1)
        self.setCentralWidget(centro)
        centro.setFocus()
        self.pestanas.blockSignals(True)  # al añadirlas no debe cambiar la pestaña elegida
        for d in self.docs:
            self._pestana(d)
        self.pestanas.blockSignals(False)
        self.rx = compilar(texto, es_re)
        self.pintar_reglas()
        self.elegir(self.doc)
        if self.isVisible():
            self.colocar()
        self.setUpdatesEnabled(True)
        for clase, maximizada, sitio, estado in abiertas:  # se rehacen con el idioma y el tema nuevos
            dlg = self.abrir_suelta(clase, estado)
            if maximizada:
                dlg.showMaximized()
            else:
                dlg.setGeometry(sitio)
        if abiertas:
            self.activateWindow()

    def colocar(self):
        """Pone ya cada pieza en su sitio: Qt lo haría en varias pasadas, con la ventana a la vista."""
        centro = self.centralWidget()
        centro.show()
        piezas = [centro, *centro.findChildren(QWidget)]
        for w in piezas:
            w.ensurePolished()
        for w in reversed(piezas):  # de dentro afuera, para que cada una sepa lo que ocupan las suyas
            if w.layout():
                w.layout().invalidate()
            w.updateGeometry()
        for w in [self, *piezas]:
            if w.layout():
                w.layout().activate()

    def ico(self, nombre, color="tinta"):
        return icono(nombre, self.c[color])

    def herramienta(self, nombre, texto, accion=None, plano=True, rotulo=""):
        b = QToolButton(icon=self.ico(nombre), toolTip=texto, accessibleName=texto, text=rotulo)
        b.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon if rotulo else Qt.ToolButtonStyle.ToolButtonIconOnly)
        b.setProperty("plano", plano)
        if accion:
            b.clicked.connect(lambda: accion())
        return b

    def _franja(self):
        franja = QFrame(objectName="franja")
        self.pestanas = Pestanas(expanding=False, drawBase=False, usesScrollButtons=True, elideMode=Qt.TextElideMode.ElideNone)
        self.pestanas.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.pestanas.setAccessibleName(t("Ficheros abiertos"))
        self.pestanas.currentChanged.connect(lambda i: self.elegir(self.docs[i]) if 0 <= i < len(self.docs) else None)
        self.lista = self.herramienta("baja", t("Ver todas las pestañas"), self.ver_lista, rotulo=" ")
        self.lista.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.boton_idioma = self.herramienta("idioma", t("Idioma"), self.ver_idiomas)
        c = QHBoxLayout(franja)
        c.setContentsMargins(6, 6, 8, 0)
        c.setSpacing(4)
        c.addWidget(self.pestanas, 1, Qt.AlignmentFlag.AlignBottom)
        odbc = [self.herramienta("odbc", t("Ver en tiempo real la conexión ODBC de una aplicación"), self.odbc, rotulo="ODBC")] if HAY_ODBC else []
        for w in (self.lista, self.herramienta("abrir", t("Abrir") + " (Ctrl+O)", self.abrir, rotulo=t("Abrir")), *odbc,
                  self.boton_idioma, self.herramienta("tema", t("Cambiar entre tema claro y oscuro"), self.cambiar_tema)):
            c.addWidget(w)
        return franja

    def _vacia(self):
        w = QWidget()
        c = QVBoxLayout(w)
        c.addStretch(1)
        for texto, prop in ((t("Arrastra aquí tus ficheros"), {"titulo": True}), (t("Cada uno se abrirá en su propia pestaña."), {"tenue": True})):
            e = etiqueta(texto, **prop)
            e.setAlignment(Qt.AlignmentFlag.AlignCenter)
            c.addWidget(e)
        c.addSpacing(10)
        c.addLayout(fila(None, boton(t("Elegir ficheros"), self.abrir, True), None))
        c.addStretch(1)
        return w

    def _contenido(self, texto, es_re):
        w = QWidget()
        c = QVBoxLayout(w)
        c.setContentsMargins(0, 0, 0, 0)
        c.setSpacing(0)
        # buscador
        self.buscador = QLineEdit(texto, objectName="buscador", placeholderText=t("Buscar texto (Ctrl+F)"), clearButtonEnabled=True)
        self.buscador.setAccessibleName(t("Buscar texto"))
        self.buscador.addAction(self.ico("lupa", "acento"), QLineEdit.ActionPosition.LeadingPosition)
        self.buscador.textChanged.connect(self.buscar)
        self.buscador.installEventFilter(self)
        self.cuenta = QLabel()
        self.boton_re = QToolButton(text=".*", checkable=True, checked=es_re, toolTip=t("Usar expresión regular"))
        self.boton_re.toggled.connect(self.buscar)
        ayuda = QToolButton(text="?", toolTip=t("Ayuda sobre expresiones regulares"))
        ayuda.clicked.connect(self.ver_ayuda)
        reglas = self.herramienta("reglas", t("Elegir qué textos se resaltan y con qué color"), self.reglas, False, " " + t("Reglas de color"))
        self.boton_filtro = self.herramienta("filtro", t("Ver debajo solo las líneas que cumplen la búsqueda o, si está vacía, las reglas de color"),
                                             plano=False, rotulo=" " + t("Filtro"))
        self.boton_filtro.setCheckable(True)
        self.boton_filtro.setChecked(self.aj.filtro)
        self.icono_filtro()
        self.boton_filtro.toggled.connect(self.poner_filtro)
        f = fila(self.buscador, self.cuenta, self.herramienta("sube", t("Anterior (Mayús+Intro)"), lambda: self.paso(-1)),
                 self.herramienta("baja", t("Siguiente (Intro)"), lambda: self.paso(1)), self.boton_re, ayuda, reglas, self.boton_filtro)
        f.setContentsMargins(14, 10, 14, 10)
        c.addLayout(f)
        self.zona_reglas = QWidget()
        self.fila_reglas = QHBoxLayout(self.zona_reglas)
        self.fila_reglas.setContentsMargins(14, 0, 14, 10)
        self.fila_reglas.setSpacing(6)
        c.addWidget(self.zona_reglas)
        # marcas de ODBC
        self.marcas = QFrame(objectName="marcas")
        self.lentas = boton("", lambda: self.saltar(self.lista_lentas()))
        self.lentas.setObjectName("lentas")
        self.lentas.setToolTip(t("Ir a la siguiente consulta lenta"))
        self.repetidas = boton("", lambda: self.saltar(self.lista_repetidas()))
        self.repetidas.setObjectName("repetidas")
        self.repetidas.setToolTip(t("Ir a la siguiente serie de consultas repetidas"))
        f = fila(etiqueta(t("Marcar lentas")), desplegable(LENTAS, self.aj.lentas, t("Marcar lentas"), lambda v: self.poner("lentas", v)), self.lentas,
                 etiqueta(t("Marcar repetidas")), desplegable(REPETIDAS, self.aj.repetidas, t("Marcar repetidas"), lambda v: self.poner("repetidas", v)),
                 self.repetidas, None)
        f.setContentsMargins(14, 6, 14, 6)
        self.marcas.setLayout(f)
        c.addWidget(self.marcas)
        # parte de un fichero grande donde aún no se ha buscado
        self.anterior = QFrame(objectName="marcas")
        self.que_falta = QLabel()
        self.boton_anterior = boton("", self.buscar_en_lo_anterior)
        self.boton_anterior.setToolTip(t("Carga el fichero hasta el principio: ocupa más memoria"))
        f = fila(self.que_falta, self.boton_anterior, None)
        f.setContentsMargins(14, 6, 14, 6)
        self.anterior.setLayout(f)
        self.anterior.hide()
        c.addWidget(self.anterior)
        self.vista = Vista(self)
        self.vista.elegida.connect(self.elegir_llamada)
        self.vista.desplazada.connect(self.pintar_pie)
        self.zona = QSplitter(Qt.Orientation.Vertical, childrenCollapsible=False)
        self.zona.setHandleWidth(3)
        self.zona.addWidget(self.vista)
        self.zona.addWidget(self._panel())
        self.panel.setVisible(self.aj.filtro)  # ya dentro de la ventana: suelto, se vería un instante como otra ventana
        self.vista.setMinimumHeight(80)
        self.zona.setSizes(self.reparto or [650, 350])
        self.zona.setStretchFactor(0, 65)
        self.zona.setStretchFactor(1, 35)
        c.addWidget(self.zona, 1)
        c.addWidget(self._detalle())
        # pie
        pie = QFrame(objectName="pie")
        self.pausa = boton("", self.pausar)
        self.vaciar = boton(t("Vaciar"), self.vaciar_odbc)
        self.vaciar.setToolTip(t("Quitar de la pestaña lo recibido hasta ahora"))
        self.boton_guardar = boton(t("Guardar"), self.guardar)
        self.boton_guardar.setToolTip(t("Guardar esta pestaña en un fichero (Ctrl+S)"))
        self.refresco = desplegable(REFRESCOS, 1000, t("Cada cuánto se lee este fichero"), self.poner_refresco,
                                    DesplegableArriba)
        self.estado = QLabel()
        self.estado.setProperty("tenue", True)
        self.estado.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.total = QLabel()
        self.total.setProperty("tenue", True)
        menos, mas = QToolButton(text="A−", toolTip=t("Reducir texto")), QToolButton(text="A+", toolTip=t("Ampliar texto"))
        menos.clicked.connect(lambda: self.cambiar_letra(-1))
        mas.clicked.connect(lambda: self.cambiar_letra(1))
        f = fila(self.pausa, self.vaciar, self.boton_guardar, QLabel(t("Refresco")), self.refresco, self.estado, self.total, menos, mas)
        f.setStretch(f.indexOf(self.estado), 1)
        f.setContentsMargins(12, 6, 12, 6)
        pie.setLayout(f)
        c.addWidget(pie)
        return w

    def _panel(self):
        self.panel = QWidget()
        self.panel.setMinimumHeight(110)
        c = QVBoxLayout(self.panel)
        c.setContentsMargins(0, 0, 0, 0)
        c.setSpacing(0)
        titulo = QFrame(objectName="titulo_filtro")
        self.que_filtra = QLabel(textFormat=Qt.TextFormat.PlainText)
        self.que_filtra.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.que_filtra.setProperty("fuerte", True)
        f = fila(self.que_filtra, self.herramienta("cerrar", t("Cerrar el filtro"), lambda: self.boton_filtro.setChecked(False)))
        f.setStretch(0, 1)
        f.setContentsMargins(14, 3, 8, 3)
        titulo.setLayout(f)
        c.addWidget(titulo)
        self.vista_filtro = VistaFiltro(self)
        self.vista_filtro.elegida.connect(self.elegir_filtrada)
        c.addWidget(self.vista_filtro, 1)
        return self.panel

    def _detalle(self):
        self.detalle = QFrame(objectName="detalle")
        self.detalle.setAccessibleName(t("Detalle de la llamada ODBC"))
        c = QVBoxLayout(self.detalle)
        c.setContentsMargins(14, 8, 14, 10)
        c.setSpacing(6)
        self.d_titulo = etiqueta(fuerte=True)
        self.d_nota = etiqueta(tenue=True)
        self.d_nota.setWordWrap(False)
        f = fila(self.d_titulo, self.d_nota, boton(t("Copiar"), self.copiar_sql),
                 self.herramienta("cerrar", t("Cerrar el detalle"), lambda: self.elegir_llamada(None)))
        f.setStretch(0, 1)
        c.addLayout(f)
        self.d_marcas = etiqueta(tenue=True)
        self.d_error = etiqueta(mal=True)
        self.d_sql = QPlainTextEdit(readOnly=True)
        self.d_sql.setFixedHeight(84)
        self.d_params = etiqueta()
        self.d_params.setMaximumHeight(64)
        self.d_filas = etiqueta(tenue=True)
        self.d_tabla = QTableWidget()
        self.d_tabla.setFixedHeight(150)
        self.d_tabla.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.d_tabla.verticalHeader().hide()
        self.d_tabla.horizontalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.d_tabla.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        for e in (self.d_error, self.d_params, self.d_titulo):
            e.setTextFormat(Qt.TextFormat.PlainText)
            e.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        for x in (self.d_marcas, self.d_error, self.d_sql, self.d_params, self.d_filas, self.d_tabla):
            c.addWidget(x)
        return self.detalle

    # --- pestañas ---
    def _pestana(self, d):
        i = self.pestanas.addTab(d.nombre)
        self.pestanas.setTabToolTip(i, d.ruta)
        cerrar = self.herramienta("cerrar", t("Cerrar ") + d.nombre, lambda: self.cerrar(d))
        cerrar.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.pestanas.setTabButton(i, QTabBar.ButtonPosition.RightSide, cerrar)
        return i

    def nueva(self, d):
        self.docs.append(d)
        self.elegir(d, self._pestana(d))

    def resizeEvent(self, e):
        super().resizeEvent(e)
        QTimer.singleShot(0, lambda: self.lista.setVisible(self.pestanas.no_caben()))

    def elegir(self, d, i=None):
        self.doc = d
        for x in self.docs:
            if not x.odbc:
                x.fuente.ajustar(oculto=x is not d)
        self.paginas.setCurrentIndex(1 if d else 0)
        self.setWindowTitle(f"{d.nombre} · {TITULO}" if d else TITULO)
        self.lista.setVisible(self.pestanas.no_caben())
        if not d:
            self.vista.doc = self.vista_filtro.doc = None
            return
        i = self.docs.index(d) if i is None else i
        if self.pestanas.currentIndex() != i:
            self.pestanas.setCurrentIndex(i)  # vuelve a entrar aquí
            return
        d.sin_ver = d.debajo = 0
        self.pestanas.setTabText(i, d.nombre)
        self.marcas.setVisible(bool(d.odbc))
        self.vaciar.setVisible(bool(d.odbc))
        self.boton_guardar.setVisible(bool(d.odbc))
        self.refresco.blockSignals(True)
        self.refresco.setCurrentIndex(self.refresco.findData(d.cada))
        self.refresco.blockSignals(False)
        self.vista.mostrar(d)
        self.vista_filtro.mostrar(Filtrado(d, self.coincidencias))
        self.pintar_detalle()
        self.pintar()

    def girar(self, paso):
        if self.docs:
            self.elegir(self.docs[(self.docs.index(self.doc) + paso) % len(self.docs)])

    def cerrar(self, d):
        if d not in self.docs:
            return
        registro.apuntar("INFO", t("Fichero cerrado: ") + d.ruta)
        hilo, d.fuente = d.fuente, None
        self.retirar(hilo)
        i = self.docs.index(d)
        self.docs.remove(d)
        self.ajustar_reloj()
        self.pestanas.blockSignals(True)
        self.pestanas.removeTab(i)
        self.pestanas.blockSignals(False)
        self.elegir(self.doc if self.doc in self.docs else self.docs[min(i, len(self.docs) - 1)] if self.docs else None)
        d.vaciar()
        QTimer.singleShot(1000, soltar_memoria)

    def ver_lista(self):
        menu = QMenu(self)
        for d in self.docs:
            a = menu.addAction(d.nombre + (f"  ({numero(d.sin_ver)})" if d.sin_ver else ""), lambda d=d: self.elegir(d))
            a.setCheckable(True)
            a.setChecked(d is self.doc)
        menu.addSeparator()
        menu.addAction(t("Cerrar todas menos la actual"), lambda: [self.cerrar(d) for d in self.docs[:] if d is not self.doc])
        menu.exec(self.lista.mapToGlobal(self.lista.rect().bottomLeft()))

    # --- ficheros ---
    def abrir(self):
        rutas, _ = QFileDialog.getOpenFileNames(self, t("Abrir"), "", t("Todos los ficheros") + " (*)")
        self.abrir_rutas(rutas)

    def abrir_rutas(self, rutas):
        for ruta in rutas:
            ruta = os.path.abspath(ruta)
            ya = next((d for d in self.docs if not d.odbc and os.path.normcase(d.ruta) == os.path.normcase(ruta)), None)
            if ya:
                self.elegir(ya)
                continue
            try:
                if not Path(ruta).is_file():
                    raise OSError(ruta)
                with open(ruta, "rb"):
                    pass
            except OSError as e:
                registro.apuntar("ERROR", t("No se ha podido abrir ") + ruta + f": {e}")
                QMessageBox.warning(self, "TrazaViva", t("No se ha podido abrir ") + ruta + f"\n\n{e.strerror or ''}")
                continue
            d = Documento(os.path.basename(ruta), ruta)
            self.poner_lector(d)
            registro.apuntar("INFO", t("Fichero abierto: ") + ruta)
            self.nueva(d)
            d.fuente.start()

    def poner_lector(self, d):
        lector = d.fuente = Lector(d.ruta, d.cada)
        lector.leido.connect(lambda lineas, parcial, n: self.llegan(d, lineas, parcial, n))
        lector.previo.connect(lambda bloques, n, inicio, sigue: self.llegan_previas(d, bloques, n, inicio, sigue))
        lector.contadas.connect(lambda n: self.contadas(d, int(n)))
        lector.perdido.connect(lambda: self.perdido(d))
        lector.fallo.connect(lambda texto: self.fallo(d, texto))
        lector.rotado.connect(lambda: self.rotado(d))

    def retirar(self, hilo):
        self.parados.append(hilo)
        hilo.finished.connect(lambda: self.parados.remove(hilo) if hilo in self.parados else None)
        hilo.parar()

    def llegan(self, d, lineas, parcial, n):
        if d not in self.docs:
            return
        d.fuente.recogido()
        d.bytes = d.previos + n
        d.ultimo = n
        primera = not d.lineas
        if primera and d.fuente.seguimiento.corte:
            d.inicio, d.delante = d.fuente.seguimiento.corte, None
        nuevas = d.anadir(lineas, parcial)
        if primera:
            d.nuevas = (0, 0.0)  # lo que ya estaba escrito no se destaca
        elif nuevas:
            registro.apuntar("DETALLE", t("Lectura de ") + d.nombre + ": " + contar(nuevas, " línea nueva", " líneas nuevas"))
        self.llegadas(d, nuevas, primera)

    def rotado(self, d):
        if d not in self.docs:
            return
        if d.inicio:
            self.perdido(d)
        d.previos += d.ultimo  # el pie cuenta también lo leído del fichero anterior
        registro.apuntar("AVISO", t("Rotado: ") + d.ruta)

    # --- parte anterior de un fichero grande ---
    def cargar_previo(self, trozos=PREVIOS):
        """Al subir, otro poco; con sys.maxsize, hasta el principio."""
        d = self.doc
        if d.inicio and (not d.cargando or trozos == sys.maxsize):
            d.cargando, d.hasta_el_principio = True, trozos == sys.maxsize
            d.fuente.pedir_previo(trozos)

    def buscar_en_lo_anterior(self):
        d = self.doc
        if d.hasta_el_principio:
            d.cargando = d.hasta_el_principio = False
            d.fuente.pedir_previo(0)
        else:
            self.cargar_previo(sys.maxsize)
        self.pintar_anterior()

    def llegan_previas(self, d, bloques, n, inicio, sigue):
        if d not in self.docs:
            return
        d.fuente.recogido()
        if not sigue:
            d.cargando = d.hasta_el_principio = False
        d.anteponer(bloques, n)
        d.inicio = int(inicio)
        if not d.inicio:
            d.delante = 0
        if d is self.doc:
            self.vista.refrescar()
            self.pintar()

    def contadas(self, d, n):
        if d.inicio:
            d.delante = n - d.previas
            if d is self.doc:
                self.vista.refrescar()
                self.vista_filtro.refrescar()
                self.pintar_pie()

    def perdido(self, d):
        """El fichero ha empezado de nuevo: queda lo cargado, y lo que hubiera antes ya no se puede leer."""
        d.inicio, d.cargando, d.hasta_el_principio = 0, False, False
        if d is self.doc:
            self.pintar()

    def pintar_anterior(self):
        """Avisa de que la búsqueda no llega al principio de un fichero grande."""
        d = self.doc
        ver = bool(d.inicio and (self.rx or self.activas))
        if ver:
            texto = t("Buscando también en lo anterior: faltan {}") if d.hasta_el_principio else t("La búsqueda no incluye los primeros {} del fichero")
            self.que_falta.setText(texto.format(tamano(d.inicio)))
            self.boton_anterior.setText(t("Parar") if d.hasta_el_principio else t("Buscar también en lo anterior"))
        self.anterior.setVisible(ver)

    def llegadas(self, d, nuevas, primera=False):
        if d is self.doc:
            if not d.seguir:
                d.debajo += nuevas
            if time.monotonic() - self.repintado > .1:
                self.repinta()
            elif not self.repintar.isActive():
                self.repintar.start()
        elif nuevas and not primera:
            d.sin_ver += nuevas
            self.pestanas.setTabText(self.docs.index(d), f"{d.nombre}  ({'99+' if d.sin_ver > 99 else d.sin_ver})")

    def repinta(self):
        self.repintar.stop()
        self.repintado = time.monotonic()
        self.vista.refrescar()
        self.pintar()

    def fallo(self, d, texto):
        if d not in self.docs:
            return
        d.aviso = t("El fichero no está disponible. Se sigue intentando.") if texto else ""
        registro.apuntar("ERROR" if texto else "INFO", f"{d.ruta}: {texto or t('disponible')}")
        self.pintar_pie()

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        self.abrir_rutas([u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()])

    # --- ODBC ---
    def odbc(self):
        dlg = DialogoODBC(self)
        if dlg.exec() and dlg.elegidas:
            self.seguir_odbc(dlg.elegidas, dlg.todas)

    def seguir_odbc(self, apps, todas, **opciones):
        a = apps[0]
        d = Documento(t("ODBC: todas") if todas else "ODBC: " + a.nombre, t("ODBC, todas las aplicaciones") if todas
                      else f"ODBC, {a.nombre} (PID {a.pid}, {a.bits or '?'} bits)", "todas" if todas else "una")
        d.fuente = SeguidorODBC(apps, todas, **opciones)
        d.tocaba = 0.0
        d.fuente.estado.connect(lambda x, y, d=d: (setattr(d, "estado", (x, y)), self.pintar_pie()))
        registro.apuntar("INFO", t("Conexión ODBC abierta: ") + d.ruta)
        self.nueva(d)
        self.ajustar_reloj()
        d.fuente.start()

    def ajustar_reloj(self):
        if any(d.odbc for d in self.docs):
            self.reloj.start()
        else:
            self.reloj.stop()

    def vaciar_odbc(self):
        self.doc.vaciar()
        self.vista.refrescar()
        self.pintar_detalle()
        self.pintar()

    def elegir_llamada(self, i):
        d = self.doc
        if i is None:
            d.actual = None
        else:
            self.vista.ir_a(i)
        self.pintar_detalle()
        self.vista.refrescar()
        self.pintar_pie()

    def pintar_detalle(self):
        d = self.doc
        x = d.llamadas[d.actual] if d and d.odbc and d.actual is not None and d.actual < len(d.llamadas) else None
        self.detalle.setVisible(bool(x))
        self.pintado = (id(x), x and x["n"], x["filas"] if x else None)
        if not x:
            return
        self.d_titulo.setText(f"{x['fn']} · {x['app']} (PID {x['pid']}) · {x['hora']} · {segundos(x['ms'])} s · handle {x['h']}")
        self.d_nota.setText("")
        marcas = [t("Consulta lenta: ") + segundos(x["ms"]) + " s"] if self.es_lenta(x) else []
        if self.es_repetida(x):
            marcas.append(t("Repetida ") + str(x["racha"]["n"]) + t(" veces seguidas"))
        self.d_marcas.setText(" · ".join(marcas))
        self.d_marcas.setVisible(bool(marcas))
        self.d_error.setText(x["error"] or "")
        self.d_error.setVisible(bool(x["error"]))
        self.d_sql.setPlainText(x["info"] or t("Sin texto"))
        nulo = lambda v: "NULL" if v is None else str(v)  # noqa: E731
        self.d_params.setText(t("Parámetros") + ":  " + "  ·  ".join(f"{i} = {nulo(v)}" for i, v in x["params"]))
        self.d_params.setVisible(bool(x["params"]))
        filas = filas_de(x)
        self.d_filas.setText(t("Resultado: ") + contar(x["n"] or 0, " fila", " filas")
                             + (". " + t("Más filas de las que se muestran aquí") if filas and x["n"] > len(filas) else ""))
        self.d_filas.setVisible(x["n"] is not None)
        self.d_tabla.setVisible(bool(filas and x["cols"]))
        self.d_tabla.clear()
        self.d_tabla.setColumnCount(len(x["cols"]))
        self.d_tabla.setRowCount(len(filas))
        self.d_tabla.setHorizontalHeaderLabels([str(c) for c in x["cols"]])
        for i, f in enumerate(filas):
            for j, v in enumerate(f):
                self.d_tabla.setItem(i, j, QTableWidgetItem(nulo(v)))
        if filas:
            self.d_tabla.resizeColumnsToContents()

    def copiar_sql(self):
        QApplication.clipboard().setText(self.d_sql.toPlainText())
        self.d_nota.setText(t("Copiado"))

    def es_lenta(self, x):
        return 0 < self.aj.lentas <= x["ms"]

    def es_repetida(self, x):
        return bool(self.aj.repetidas and x["racha"] and x["racha"]["n"] >= self.aj.repetidas)

    def lista_lentas(self):
        return self.doc.escaneo(("lentas", self.aj.lentas), self.es_lenta, True).aciertos if self.aj.lentas else []

    def lista_repetidas(self):
        return [r["en"] for r in self.doc.rachas if r["n"] >= self.aj.repetidas] if self.aj.repetidas else []

    def saltar(self, lista):
        if lista:
            i = -1 if self.doc.actual is None else self.doc.actual
            self.elegir_llamada(next((x for x in lista if x > i), lista[0]))

    def guardar(self):
        d = self.doc
        if not d or not d.odbc:
            return
        d.avanzar(5)
        lista = self.coincidencias()
        dlg = DialogoGuardar(self, len(d.lineas), len(lista))
        if not dlg.exec():
            return
        nombre = d.nombre.replace("ODBC: ", "odbc-").removesuffix(".exe") + time.strftime("_%Y-%m-%d_%H%M") + ".txt"
        ruta, _ = QFileDialog.getSaveFileName(self, t("Guardar como…"), str(Path.home() / nombre), t("Ficheros de texto") + " (*.txt)")
        if not ruta:
            return
        try:
            n = self.escribir(ruta, list(lista) if dlg.solo.isChecked() else range(len(d.lineas)), dlg.filas.isChecked())
            self.aviso_pie(t("Guardado: ") + contar(n, " línea", " líneas"))
            registro.apuntar("INFO", t("Guardado: ") + ruta)
        except OSError as e:
            registro.apuntar("ERROR", t("No se ha podido guardar: ") + str(e))
            QMessageBox.warning(self, "TrazaViva", t("No se ha podido guardar: ") + str(e))

    def escribir(self, ruta, indices, completo):
        d = self.doc
        nulo = lambda v: "NULL" if v is None else str(v)  # noqa: E731
        with open(ruta, "w", encoding="utf-8-sig") as f:
            f.write(cabecera_odbc(d.odbc == "todas") + "\n")
            for i in indices:
                x = d.llamadas[i]
                f.write(d.lineas[i] + "\n")
                if x["error"]:
                    f.write("    " + t("Error") + ": " + " ".join(x["error"].split()) + "\n")
                if completo and x["params"]:
                    f.write("    " + t("Parámetros") + ": " + " · ".join(f"{k} = {nulo(v)}" for k, v in x["params"]) + "\n")
                if completo and (filas := filas_de(x)):
                    f.write("    " + t("Filas devueltas") + ": " + " | ".join(map(str, x["cols"])) + "\n")
                    f.writelines("      " + " | ".join(map(nulo, r)) + "\n" for r in filas)
                    if x["n"] > len(filas):
                        f.write("      … " + t("Más filas de las que se muestran aquí") + "\n")
        return len(indices)

    # --- búsqueda y reglas ---
    def buscar(self, *_):
        self.rx = compilar(self.buscador.text(), self.boton_re.isChecked())
        if self.doc:
            self.doc.actual = None
            self.vista_filtro.mostrar(Filtrado(self.doc, self.coincidencias))
            self.filtro_pintado = 0.0
            if not self.buscador.text():  # la búsqueda pudo dejar la vista desplazada a la derecha
                self.vista.horizontalScrollBar().setValue(0)
            self.pintar_detalle()
            self.vista.refrescar()
            self.pintar()

    def icono_filtro(self):
        self.boton_filtro.setIcon(self.ico("filtro", "fondo" if self.boton_filtro.isChecked() else "tinta"))

    def poner_filtro(self, si):
        if not si:
            self.reparto = self.zona.sizes()
        self.aj.filtro = si
        self.guardar_ajustes()
        self.icono_filtro()
        self.panel.setVisible(si)
        if self.doc:
            self.vista.refrescar()
            self.pintar()

    def elegir_filtrada(self, i):
        self.elegir_llamada(i)
        self.pintar()

    def pintar_filtro(self):
        """El panel, como mucho cuatro veces por segundo mientras la búsqueda avanza."""
        ahora = time.monotonic()
        if not self.aj.filtro or not self.al_dia and ahora - self.filtro_pintado < .25:
            return
        self.filtro_pintado = ahora
        texto = self.buscador.text()
        if self.rx is False:
            titulo = t("Expresión no válida")
        elif self.rx:
            titulo = t("Líneas que cumplen: ") + texto
        elif self.activas:
            titulo = t("Líneas que cumplen: ") + "  ·  ".join(r["texto"] for r in self.activas)
        else:
            titulo = t("Escribe en el buscador o activa una regla de color para filtrar")
        self.que_filtra.setText(titulo)
        self.vista_filtro.refrescar()

    def escaneo_busqueda(self):
        rx = self.rx
        return self.doc.escaneo(("buscar", rx), rx)

    def escaneo_regla(self, r):
        rx = r["rx"]
        return self.doc.escaneo((f"regla{r['id']}", rx), rx)

    def coincidencias(self):
        if self.rx:
            return self.escaneo_busqueda().aciertos
        reglas = self.reglas_activas()
        if self.rx is False or not reglas:
            return []
        if len(reglas) == 1:
            return self.escaneo_regla(reglas[0]).aciertos
        varias = tuple(r["rx"] for r in reglas)
        return self.doc.escaneo(("reglas", varias), lambda x: any(encaja(rx, x) for rx in varias)).aciertos

    def paso(self, sentido):
        d = self.doc
        lista = self.coincidencias() if d else []
        if not lista:
            return
        i = d.actual
        if i is None:
            destino = lista[0 if sentido > 0 else -1]
        elif sentido > 0:
            destino = lista[bisect.bisect_right(lista, i) % len(lista)]
        else:
            destino = lista[bisect.bisect_left(lista, i) - 1]
        self.vista.ir_a(destino)
        self.pintar_detalle()
        self.vista.refrescar()
        self.pintar()

    def eventFilter(self, quien, e):
        if quien is self.buscador and e.type() == QEvent.Type.KeyPress:
            if e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                self.paso(-1 if e.modifiers() & Qt.KeyboardModifier.ShiftModifier else 1)
                return True
            if e.key() == Qt.Key.Key_Escape:
                self.buscador.clear()
                return True
        return super().eventFilter(quien, e)

    def ir_a_buscar(self):
        self.buscador.setFocus()
        self.buscador.selectAll()

    def insertar(self, pieza):
        self.boton_re.setChecked(True)
        self.buscador.insert(pieza)
        if pieza[0] == "(" and pieza[-1] == ")":  # para seguir escribiendo dentro
            self.buscador.cursorBackward(False)

    def ver_ayuda(self):
        if not self.ayuda:
            self.ayuda = DialogoAyuda(self)
        self.ayuda.show()
        self.ayuda.raise_()

    def reglas(self):
        dlg = DialogoReglas(self)
        if dlg.exec():
            self.aj.color, self.aj.reglas = dlg.buscador.color, dlg.reglas()
            registro.apuntar("INFO", t("Reglas de color aplicadas: ") + str(len(self.aj.reglas)))
            self.reglas_cambiadas()

    def reglas_cambiadas(self):
        self.guardar_ajustes()
        self.compilar_reglas()
        self.pintar_reglas()
        if self.doc:
            self.vista.refrescar()
            self.pintar()

    def compilar_reglas(self):
        self.compiladas = [{**r, "id": i, "rx": compilar(r["texto"], r["re"])} for i, r in enumerate(self.aj.reglas)]
        self.activas = [r for r in self.compiladas if r["activa"] and r["rx"]]

    def reglas_activas(self):
        return self.activas

    def pintar_reglas(self):
        while (x := self.fila_reglas.takeAt(0)):
            if x.widget():
                x.widget().deleteLater()
        self.zona_reglas.setVisible(bool(self.compiladas))
        self.fila_reglas.addWidget(etiqueta(t("Reglas"), tenue=True))
        self.fichas = []
        self.contado = (None, 0.0, False)
        for r in self.compiladas:
            ficha = QPushButton(toolTip=t("Dejar de resaltar sin quitarlo") if r["activa"] else t("Volver a resaltar"))
            quitar = QToolButton(text="✕", toolTip=t("Quitar la regla ") + r["texto"], accessibleName=t("Quitar la regla ") + r["texto"])
            if r["activa"]:
                color = f"background: {r['color']}; color: {tinta_sobre(r['color'])}; border-color: {r['color']};"
            else:
                color = f"color: {self.c['tenue']};"
            ficha.setFixedHeight(30)
            quitar.setFixedHeight(30)
            ficha.setStyleSheet(color + "font-weight: 600; border-top-right-radius: 0; border-bottom-right-radius: 0;")
            quitar.setStyleSheet(color + "border-top-left-radius: 0; border-bottom-left-radius: 0; padding: 5px 8px;")
            ficha.clicked.connect(lambda _=0, i=r["id"]: self.alternar_regla(i))
            quitar.clicked.connect(lambda _=0, i=r["id"]: self.quitar_regla(i))
            f = fila(ficha, quitar)
            f.setSpacing(0)
            hueco = QWidget()
            hueco.setLayout(f)
            self.fila_reglas.addWidget(hueco)
            self.fichas.append((r, ficha))
        self.fila_reglas.addStretch(1)

    def alternar_regla(self, i):
        self.aj.reglas[i]["activa"] = not self.aj.reglas[i]["activa"]
        self.reglas_cambiadas()

    def quitar_regla(self, i):
        del self.aj.reglas[i]
        self.reglas_cambiadas()

    # --- estado en pantalla ---
    def latido(self):
        ahora = time.monotonic()
        for d in self.docs:
            if d.odbc and not d.pausado and d.fuente.pendientes and ahora >= d.tocaba:
                d.tocaba = ahora + (d.cada or AUTOMATICO) / 1000
                antes = len(d.lineas)
                nuevas = sum(d.anadir_llamada(x) for x in d.fuente.tomar())
                if nuevas:
                    d.nuevas = (antes, ahora)
                self.llegadas(d, nuevas)
                if d is self.doc and d.actual is not None:
                    x = d.llamadas[d.actual]
                    if self.pintado != (id(x), x["n"], x["filas"]):
                        self.pintar_detalle()

    def seguir_buscando(self):
        if self.doc:
            self.pintar()
            if self.al_dia:
                self.vista.viewport().update()

    def pintar(self):
        """Recuentos de la búsqueda, las reglas y las marcas."""
        d = self.doc
        if not d:
            return
        lista = self.coincidencias()
        lentas = self.lista_lentas() if d.odbc else []
        for r in self.activas:
            self.escaneo_regla(r)
        # Las búsquedas que ya no se enseñan dejan de gastar tiempo y memoria.
        d.conservar({"buscar" if self.rx else "reglas", "lentas", *(f"regla{r['id']}" for r in self.activas)})
        self.al_dia = d.avanzar()
        if not self.al_dia and not self.seguido.isActive():
            self.seguido.start()
        if self.toca_contar(d):
            self.pintar_cuentas(d, lista, lentas)
        self.lista.setText(str(len(self.docs)) + " ")
        self.pintar_filtro()
        self.pintar_anterior()
        self.pintar_pie()

    def toca_contar(self, d):
        """Los recuentos cambian al ritmo del refresco, para que se puedan leer; si cambia lo que se busca, al momento."""
        que = (id(d), self.rx, tuple(r["rx"] for r in self.activas),
               d.actual and d.actual - d.previas, self.aj.lentas, self.aj.repetidas)
        antes, cuando, buscando = self.contado
        ahora = time.monotonic()
        if que == antes and not (buscando and self.al_dia):
            falta = cuando + (.5 if self.al_dia else max(.5, d.cada / 1000)) - ahora
            if falta > 0:
                if self.al_dia:
                    self.recontar.start(int(falta * 1000) + 1)
                return False
        self.contado = (que, ahora, que != antes and not self.al_dia)
        return True

    def pintar_cuentas(self, d, lista, lentas):
        k = -1 if d.actual is None else bisect.bisect_left(lista, d.actual)
        mas = "" if self.al_dia else "…"
        if self.rx is False:
            texto = t("Expresión no válida")
        elif not self.rx and not self.activas:
            texto = ""
        elif not lista or self.contado[2]:
            texto = t("Sin resultados") if self.al_dia else t("Buscando…")
        elif 0 <= k < len(lista) and lista[k] == d.actual:
            texto = numero(k + 1) + t(" de ") + numero(len(lista)) + mas
        else:
            texto = contar(len(lista), " línea", " líneas") + mas
        self.cuenta.setText(texto)
        self.cuenta.setStyleSheet(f"color: {self.c['error' if self.rx is False else 'tenue']};")
        for r, ficha in self.fichas:
            nombre = r["texto"] if len(r["texto"]) < 25 else r["texto"][:24] + "…"
            cuenta = "   " + numero(len(self.escaneo_regla(r).aciertos)) if r in self.activas else ""
            ficha.setText(nombre.replace("&", "&&") + cuenta)
        if d.odbc:
            self.lentas.setText(contar(len(lentas), " lenta", " lentas"))
            self.lentas.setEnabled(bool(lentas))
            n = len(self.lista_repetidas())
            self.repetidas.setText(contar(n, " serie", " series"))
            self.repetidas.setEnabled(n > 0)

    def pintar_pie(self):
        d = self.doc
        if not d:
            return
        parado = d.pausado or not d.seguir  # también al subir con la rueda, buscar o seleccionar texto
        if parado != self.pausa.property("parado"):
            self.pausa.setProperty("parado", parado)
            self.pausa.setText(t("Continuar") if parado else t("Pausar"))
            self.pausa.setIcon(self.ico("sigue" if parado else "pausa"))
        vivo = t("En pausa") if d.pausado else self.estado_odbc(d) if d.odbc else t("En vivo") if d.seguir else t("En vivo, desplazamiento detenido")
        grande = t("Fichero grande: sube para ver lo anterior") if d.inicio and not d.aviso else ""
        self.estado.setText("   ·   ".join(x for x in (d.aviso or vivo, grande, d.ruta) if x))
        self.estado.setToolTip(self.estado.text())
        lineas = contar(d.total_lineas(), " línea", " líneas") if d.delante is not None else t("Contando líneas…") if d.inicio else ""
        self.total.setText(", ".join(x for x in (lineas, tamano(d.bytes)) if x))

    def estado_odbc(self, d):
        texto, dato = d.estado
        texto = t(texto)
        return texto.format(dato) if "{}" in texto else texto + (dato if texto.endswith(": ") else "")

    def aviso_pie(self, texto):
        self.estado.setText(texto)

    def pausar(self):
        d = self.doc
        d.pausado = not d.pausado and d.seguir  # con el desplazamiento detenido, un clic basta para continuar
        if not d.odbc:
            d.fuente.ajustar(pausado=d.pausado)
        if not d.pausado:
            d.seguir = True
            self.vista.refrescar()
        registro.apuntar("INFO", (t("Lectura en pausa: ") if d.pausado else t("Lectura reanudada: ")) + d.nombre)
        self.pintar_pie()

    def poner_refresco(self, ms):
        self.doc.cada = ms
        if self.doc.odbc:
            self.doc.tocaba = 0.0
        else:
            self.doc.fuente.ajustar(cada=ms)
        registro.apuntar("INFO", t("Refresco de ") + f"{self.doc.nombre}: {self.refresco.currentText()}")

    def poner(self, clave, valor):
        setattr(self.aj, clave, valor)
        self.guardar_ajustes()
        self.pintar_detalle()
        self.vista.refrescar()
        self.pintar()

    def cambiar_letra(self, paso):
        self.aj.letra = max(7, min(24, self.aj.letra + paso))
        self.guardar_ajustes()
        self.vista.poner_letra(self.aj.letra)
        self.vista_filtro.poner_letra(self.aj.letra)

    def cambiar_tema(self):
        self.aj.oscuro = not self.aj.oscuro
        self.guardar_ajustes()
        registro.apuntar("INFO", t("Tema ") + (t("oscuro") if self.aj.oscuro else t("claro")))
        self.construir()

    def ver_idiomas(self):
        menu = QMenu(self)
        for codigo, nombre in IDIOMAS:
            a = menu.addAction(nombre, lambda c=codigo: self.cambiar_idioma(c))
            a.setCheckable(True)
            a.setChecked(codigo == idioma())
        menu.exec(self.boton_idioma.mapToGlobal(self.boton_idioma.rect().bottomLeft()))

    def cambiar_idioma(self, codigo):
        self.aj.idioma = codigo
        self.guardar_ajustes()
        poner_idioma(codigo)
        traducir_qt(QApplication.instance())
        for d in self.docs:
            d.traducir()
            if d.odbc == "todas":
                d.nombre, d.ruta = t("ODBC: todas"), t("ODBC, todas las aplicaciones")
        self.construir()

    def guardar_ajustes(self):
        try:
            self.aj.guardar()
        except OSError as e:
            registro.apuntar("ERROR", t("Ajustes: ") + str(e))

    # --- diagnóstico y cierre ---
    def diagnostico(self):
        self.abrir_suelta(DialogoDiagnostico)

    def abrir_suelta(self, clase, estado=None):
        """Ventana que deja seguir usando la principal; si ya está abierta, la trae delante."""
        dlg = self.sueltas.get(clase)
        if not dlg:
            dlg = self.sueltas[clase] = clase(self)
            dlg.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)  # al cerrarla se paran sus relojes
            dlg.finished.connect(lambda _: self.sueltas.pop(clase, None))
            if estado is not None:
                dlg.poner_estado(estado)
        dlg.setWindowState(dlg.windowState() & ~Qt.WindowState.WindowMinimized)
        dlg.show()
        dlg.raise_()
        dlg.activateWindow()
        return dlg

    def cerrar_sueltas(self):
        for dlg in list(self.sueltas.values()):
            dlg.close()

    def activar_log(self, si):
        if not si:
            registro.apuntar("INFO", t("Log desactivado"))
        registro.activo = self.aj.log = si
        self.guardar_ajustes()
        if si:
            registro.apuntar("INFO", t("Log activado") + f", TrazaViva {VERSION}")
            registro.apuntar("INFO", t("Ficheros abiertos: ") + str(len(self.docs)))
            for d in self.docs:
                registro.apuntar("INFO", d.ruta + ", " + contar(len(d.lineas), " línea", " líneas"))

    def closeEvent(self, e):
        self.cerrar_sueltas()
        self.reloj.stop()
        hilos = [d.fuente for d in self.docs] + self.parados
        for h in hilos:
            h.parar()
        limite = time.monotonic() + 5  # hay que soltar las aplicaciones seguidas antes de salir
        for h in hilos:
            h.wait(max(1, int((limite - time.monotonic()) * 1000)))
        if b := getattr(self, "buscador_odbc", None):
            b.wait(3000)
        super().closeEvent(e)
