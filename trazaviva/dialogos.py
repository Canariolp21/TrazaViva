"""Ventanas de ODBC, reglas de color, ayuda, guardado y diagnóstico."""
import html
import re
import time
from pathlib import Path

from PySide6.QtCore import QRectF, Qt, QTimer, QUrl
from PySide6.QtGui import QColor, QDesktopServices, QPainter, QSyntaxHighlighter
from PySide6.QtWidgets import (QAbstractButton, QAbstractItemView, QApplication, QButtonGroup, QCheckBox, QColorDialog,
                               QComboBox, QDialog, QFileDialog, QFrame,
                               QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMenu, QMessageBox, QPlainTextEdit, QPushButton,
                               QRadioButton, QScrollArea, QStackedWidget, QTableWidget, QTableWidgetItem, QToolButton, QVBoxLayout,
                               QWidget)

from . import VERSION, registro
from .documento import compilar
from .ejemplos import HABITUALES, PIEZAS, TIPOS
from .estilo import PALETA, icono, muestra, tinta_sobre
from .odbc import Buscador
from .textos import contar, numero, t, tamano


def etiqueta(texto="", **propiedades):
    e = QLabel(texto)
    e.setWordWrap(True)
    for k, v in propiedades.items():
        e.setProperty(k, v)
    return e


def boton(texto, accion, principal=False):
    b = QPushButton(texto)
    b.setAutoDefault(principal)
    b.setDefault(principal)
    if principal:
        b.setProperty("principal", True)
    b.clicked.connect(lambda: accion())
    return b


def fila(*piezas):
    """Piezas en horizontal; None es un hueco que se estira."""
    c = QHBoxLayout()
    c.setContentsMargins(0, 0, 0, 0)
    c.setSpacing(8)
    for p in piezas:
        c.addStretch(1) if p is None else c.addLayout(p) if isinstance(p, QHBoxLayout) else c.addWidget(p)
    return c


class Dialogo(QDialog):
    def __init__(self, ventana, titulo, ancho, alto=0):
        super().__init__(ventana)
        self.v = ventana
        self.setWindowTitle(titulo)
        self.resize(ancho, alto or 200)
        self.alto = alto
        self.caja = QVBoxLayout(self)
        self.caja.setContentsMargins(20, 18, 20, 16)
        self.caja.setSpacing(12)

    def estado(self):
        """Lo que hay que conservar si la ventana se rehace al cambiar de idioma o de tema."""
        return None

    def showEvent(self, e):
        super().showEvent(e)
        if not self.alto:  # la altura justa para que quepan los textos
            self.resize(self.width(), max(self.caja.heightForWidth(self.width()), self.minimumSizeHint().height()))


class DialogoODBC(Dialogo):
    def __init__(self, ventana):
        super().__init__(ventana, t("Conexiones ODBC"), 760, 580)
        self.apps, self.elegidas = [], None
        self.caja.addWidget(etiqueta(t("Aplicaciones que están usando ODBC ahora. Elige una, o todas, para ver en tiempo real todo lo que hace por ODBC: conexiones, consultas con sus parámetros, resultados, tiempos y errores.")))
        self.filtro = QLineEdit(placeholderText=t("Filtrar por aplicación, PID o controlador"))
        self.filtro.textChanged.connect(self.pintar)
        self.actualizar = boton(t("Actualizar lista"), self.buscar)
        self.caja.addLayout(fila(self.filtro, self.actualizar))
        self.tabla = QTableWidget(0, 4)
        self.tabla.setHorizontalHeaderLabels([t("Aplicación"), "PID", "Bits", t("Controlador")])
        self.tabla.verticalHeader().hide()
        self.tabla.setShowGrid(False)
        self.tabla.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tabla.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.tabla.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        cab = self.tabla.horizontalHeader()
        cab.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        cab.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        cab.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.tabla.itemSelectionChanged.connect(self._elegir)
        self.tabla.doubleClicked.connect(lambda *_: self.accept() if self.elegidas else None)
        self.caja.addWidget(self.tabla, 1)
        self.caja.addWidget(etiqueta(t("Engancharse a una aplicación puede llegar a cerrarla. Guarda antes lo que tengas a medias en ella."), fuerte=True))
        self.caja.addWidget(etiqueta(t("Se ve lo que ocurra desde que te conectes, no lo anterior. Puede incluir datos personales. Las contraseñas de conexión se ocultan.") + " "
                                     + t("Si tu aplicación no sale, puede que haga falta abrir TrazaViva como administrador."), tenue=True))
        self.nota = etiqueta("", tenue=True)
        self.ver = boton(t("Ver en tiempo real"), self.accept, True)
        pie = fila(self.nota, boton(t("Cancelar"), self.reject), self.ver)
        pie.setStretch(0, 1)
        self.caja.addLayout(pie)
        self.buscador = ventana.buscador_odbc = Buscador()  # lo guarda la ventana por si se cierra antes el diálogo
        self.buscador.listo.connect(self.recibir)
        self.buscar()

    def buscar(self):
        if self.buscador.isRunning():
            return
        self.nota.setText(t("Buscando aplicaciones…"))
        self.ver.setEnabled(False)
        self.actualizar.setEnabled(False)
        self.buscador.start()

    def recibir(self, apps):
        self.apps = apps
        self.actualizar.setEnabled(True)
        self.pintar()
        self.nota.setText(t("Lista actualizada a las ") + time.strftime("%H:%M:%S") + "." if apps
                          else t("Ninguna aplicación accesible está usando ODBC ahora."))

    def pintar(self):
        q = self.filtro.text().lower()
        self.visibles = [[a] for a in self.apps if q in f"{a.nombre} {a.pid} {a.controlador}".lower()]
        filas = [(a.nombre, str(a.pid), str(a.bits or "?"), a.controlador) for [a] in self.visibles]
        if self.apps and not q:
            self.visibles.insert(0, self.apps)
            filas.insert(0, (t("Todas las aplicaciones"), "", "", t("De 32 y 64 bits")))
        self.tabla.clearSelection()
        self.tabla.setRowCount(len(filas))
        for i, celdas in enumerate(filas):
            for j, x in enumerate(celdas):
                self.tabla.setItem(i, j, QTableWidgetItem(x))
        self._elegir()
        if self.apps:
            self.nota.setText(t("Elige una aplicación.") if filas else t("Ninguna aplicación cumple el filtro."))

    def _elegir(self):
        i = next((x.row() for x in self.tabla.selectionModel().selectedRows()), -1)
        self.elegidas = self.visibles[i] if 0 <= i < len(self.visibles) else None
        self.todas = bool(self.elegidas) and self.tabla.item(i, 1).text() == ""
        self.ver.setEnabled(bool(self.elegidas))
        if self.elegidas:
            self.nota.setText("")


class BotonColor(QToolButton):
    def __init__(self, color):
        super().__init__()
        self.setToolTip(t("Color"))
        self.setAccessibleName(t("Color"))
        self.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        menu = QMenu(self)
        for c, nombre in PALETA:
            menu.addAction(muestra(c), t(nombre), lambda c=c: self.poner(c))
        menu.addSeparator()
        menu.addAction(t("Color personalizado") + "…", self.otro)
        self.setMenu(menu)
        self.poner(color)

    def poner(self, color):
        self.color = color
        self.setIcon(muestra(color))

    def otro(self):
        c = QColorDialog.getColor(QColor(self.color), self, t("Color personalizado"))
        if c.isValid():
            self.poner(c.name())


class FilaRegla(QWidget):
    def __init__(self, dialogo, r):
        super().__init__()
        self.activa = QCheckBox(checked=r["activa"], toolTip=t("Regla activa"), accessibleName=t("Regla activa"))
        self.texto = QLineEdit(r["texto"], placeholderText=t("Texto que se resalta"))
        self.re = QToolButton(text=".*", checkable=True, checked=r["re"], toolTip=t("Usar expresión regular"))
        self.color = BotonColor(r["color"])
        self.que = QComboBox(accessibleName=t("Qué se colorea"))
        self.que.addItems([t("Solo el texto"), t("Toda la línea")])
        self.que.setCurrentIndex(int(r["linea"]))
        quitar = QToolButton(icon=icono("cerrar", dialogo.v.c["tinta"]), toolTip=t("Eliminar la regla"))
        quitar.clicked.connect(lambda: dialogo.quitar(self))
        self.setLayout(fila(self.activa, self.texto, self.re, self.color, self.que, quitar))
        self.texto.textChanged.connect(dialogo.comprobar)
        self.re.toggled.connect(dialogo.comprobar)

    def valor(self):
        return {"texto": self.texto.text(), "re": self.re.isChecked(), "color": self.color.color,
                "linea": self.que.currentIndex() == 1, "activa": self.activa.isChecked()}


class DialogoReglas(Dialogo):
    def __init__(self, ventana):
        super().__init__(ventana, t("Reglas de color"), 720, 480)
        self.buscador = BotonColor(ventana.aj.color)
        textos = QVBoxLayout()
        textos.addWidget(etiqueta(t("Color del buscador"), fuerte=True))
        textos.addWidget(etiqueta(t("El que se usa para lo que escribes en el campo de búsqueda."), tenue=True))
        arriba = QHBoxLayout()
        arriba.addLayout(textos, 1)
        arriba.addWidget(self.buscador)
        self.caja.addLayout(arriba)
        self.caja.addWidget(etiqueta(t("Reglas"), fuerte=True))
        self.caja.addWidget(etiqueta(t("Cada texto se resalta con su color en todas las pestañas, también en las líneas que van llegando."), tenue=True))
        dentro = QWidget()
        self.lista = QVBoxLayout(dentro)
        self.lista.setContentsMargins(0, 0, 6, 0)
        self.lista.addStretch(1)
        zona = QScrollArea(widgetResizable=True, frameShape=QFrame.Shape.NoFrame)
        zona.setWidget(dentro)
        self.caja.addWidget(zona, 1)
        self.nada = etiqueta(t("Aún no hay reglas. Añade la primera."), tenue=True)
        self.mal = etiqueta(t("Esta expresión regular no es válida. Corrígela o desactiva «.*»."), mal=True)
        self.caja.addWidget(self.nada)
        self.caja.addWidget(self.mal)
        self.aplicar = boton(t("Aplicar"), self.accept, True)
        nuevas = [boton(t("Nueva regla"), lambda: self.nueva("", True))]
        q = ventana.buscador.text()
        if q:
            nuevas.append(boton(t("Añadir la búsqueda actual:") + " " + (q if len(q) < 25 else q[:24] + "…"),
                                lambda: self.nueva(q, ventana.boton_re.isChecked())))
        self.caja.addLayout(fila(*nuevas, None, boton(t("Cancelar"), self.reject), self.aplicar))
        self.filas = []
        for r in ventana.aj.reglas:
            self.poner(r)
        self.comprobar()

    def poner(self, r):
        f = FilaRegla(self, r)
        self.filas.append(f)
        self.lista.insertWidget(self.lista.count() - 1, f)
        return f

    def nueva(self, texto, es_re):
        usados = {f.color.color for f in self.filas}
        color = next((c for c, _ in PALETA[1:] if c not in usados), PALETA[1][0])
        self.poner({"texto": texto, "re": es_re, "color": color, "linea": False, "activa": True}).texto.setFocus()
        self.comprobar()

    def quitar(self, f):
        self.filas.remove(f)
        f.deleteLater()
        self.comprobar()

    def comprobar(self):
        malas = 0
        for f in self.filas:
            mala = compilar(f.texto.text(), f.re.isChecked()) is False
            malas += mala
            if f.texto.property("malo") != mala:
                f.texto.setProperty("malo", mala)
                f.texto.style().unpolish(f.texto)
                f.texto.style().polish(f.texto)
        self.mal.setVisible(malas > 0)
        self.nada.setVisible(not self.filas)
        self.aplicar.setEnabled(not malas)

    def reglas(self):
        return [v for f in self.filas if (v := f.valor())["texto"]]


class DialogoAyuda(Dialogo):
    def __init__(self, ventana):
        super().__init__(ventana, t("Ayuda sobre expresiones regulares"), 720, 680)
        self.mono = ventana.vista.fuente.family()
        self.setStyleSheet(f"[codigo=\"true\"] {{ font-family: '{self.mono}', Consolas; text-align: left; }}")
        self.caja.addWidget(etiqueta(t("Buscar con expresiones regulares"), titulo=True))
        self.caja.addWidget(etiqueta(t("Escribe un patrón en el buscador y se resaltará todo lo que encaje. Con Intro vas a la coincidencia siguiente y con Mayús+Intro a la anterior. El botón")
                                     + " <b>.*</b> " + t("activa o desactiva las expresiones regulares: desactívalo para buscar el texto tal cual.")))
        segmento = QFrame(objectName="segmento")
        botones = QHBoxLayout(segmento)
        botones.setContentsMargins(3, 3, 3, 3)
        botones.setSpacing(2)
        self.grupo = QButtonGroup(self)
        self.hojas = QStackedWidget()
        self.partes = []  # crear de golpe las tres hojas retrasaría la ventana: ver «seguir»
        self.resto = QTimer(self, interval=5, timeout=self.seguir)
        for i, (nombre, nota, bloques, accion) in enumerate((
                (t("Habituales"), t("Los datos que más se buscan en un log. Haz clic en una expresión para buscarla."), HABITUALES, self.ejemplo),
                (t("Por tipo"), t("Todo lo que admite TrazaViva, con dos ejemplos de cada tipo. Haz clic en uno para buscarlo."), TIPOS, self.ejemplo),
                (t("Piezas"), t("Haz clic en una pieza para añadirla a tu búsqueda."), [("", "", PIEZAS)], ventana.insertar))):
            b = QToolButton(text=nombre, checkable=True, checked=i == 0)
            self.grupo.addButton(b, i)
            botones.addWidget(b)
            zona = QScrollArea(widgetResizable=True, frameShape=QFrame.Shape.NoFrame)
            self.hojas.addWidget(zona)
            self.partes.append(self.hoja(zona, nota, bloques, accion))
        self.grupo.idClicked.connect(self.ver_hoja)
        self.caja.addLayout(fila(segmento, None))
        self.caja.addWidget(self.hojas, 1)
        pie = fila(etiqueta(t("¿Quieres más detalle? La explicación completa, con más ejemplos, está en el manual."), tenue=True), boton(t("Cerrar"), self.close))
        pie.setStretch(0, 1)
        self.caja.addLayout(pie)
        self.ver_hoja(0)
        self.resto.start()

    def ver_hoja(self, i):
        """La hoja se enseña siempre entera: si faltaba algo por crear, se crea antes."""
        for _ in self.partes[i]:
            pass
        self.hojas.setCurrentIndex(i)

    def seguir(self):
        """Las hojas que no se ven se crean a ratos, con la ventana ya abierta."""
        fin = time.perf_counter() + 0.01
        for parte in self.partes:
            for _ in parte:
                if time.perf_counter() > fin:
                    return
        self.resto.stop()

    def hoja(self, zona, nota, bloques, accion):
        """Llena la hoja por partes: se detiene tras cada expresión."""
        dentro = QWidget()
        zona.setWidget(dentro)
        lista = QVBoxLayout(dentro)
        lista.setSpacing(4)
        lista.setContentsMargins(0, 0, 6, 0)
        lista.addWidget(etiqueta(nota, tenue=True))
        for titulo, forma, datos in bloques:
            if titulo:
                nombre = etiqueta(t(titulo), fuerte=True)
                signo = QLabel(forma, textFormat=Qt.TextFormat.PlainText)
                signo.setProperty("codigo", True)
                signo.setProperty("tenue", True)
                f = fila(nombre, signo)
                f.setStretch(0, 1)
                f.setContentsMargins(0, 10, 0, 0)
                lista.addLayout(f)
            for codigo, texto, *muestra in datos:
                b = QPushButton("\n".join(codigo[i:i + 36] for i in range(0, len(codigo), 36)).replace("&", "&&"))
                b.setProperty("codigo", True)
                b.setFixedWidth(300)
                b.setAutoDefault(False)
                b.clicked.connect(lambda _=0, c=codigo: accion(c))
                e = etiqueta(html.escape(t(texto)) + (f"<br>{self.muestra(codigo, muestra[0])}" if muestra else ""), textFormat=Qt.TextFormat.RichText)
                f = fila(b, e)
                f.setStretch(1, 1)
                lista.addLayout(f)
                yield
        lista.addStretch(1)

    def muestra(self, codigo, texto):
        """El texto de ejemplo con lo que encuentra la expresión marcado, como en la ventana principal."""
        def visible(x):  # el HTML junta los espacios seguidos y quita los de los extremos
            x = html.escape(x).replace("\t", "\u00a0" * 4)
            return x.replace(" ", "\u00a0") if x.isspace() else x.replace("  ", "\u00a0\u00a0")

        partes, i, color = [], 0, self.v.aj.color
        for m in re.finditer(codigo, texto, re.IGNORECASE):
            if m[0]:
                partes += [visible(texto[i:m.start()]), f'<span style="background-color: {color}; color: {tinta_sobre(color)};">{visible(m[0])}</span>']
                i = m.end()
        partes.append(visible(texto[i:]))
        return (f"<span style=\"color: {self.v.c['tenue']};\">{t('Ejemplo:')}</span> "
                f"<span style=\"font-family: '{self.mono}', Consolas;\">{''.join(partes)}</span>")

    def ejemplo(self, codigo):
        self.v.boton_re.setChecked(True)
        self.v.buscador.setText(codigo)
        self.close()


class DialogoGuardar(Dialogo):
    def __init__(self, ventana, total, encajan):
        super().__init__(ventana, t("Guardar en un fichero"), 520)
        q = ventana.buscador.text()
        self.caja.addWidget(etiqueta(t("Qué guardar"), fuerte=True))
        self.todo = QRadioButton(t("Toda la pestaña") + " · " + contar(total, " línea", " líneas"), checked=True)
        self.solo = QRadioButton((t("Solo lo que coincide con «") + q + t("»") if q else t("Solo las líneas con reglas de color"))
                                 + " · " + contar(encajan, " línea", " líneas"), enabled=encajan > 0)
        self.grupo = QButtonGroup(self)
        for b in (self.todo, self.solo):
            self.grupo.addButton(b)
            self.caja.addWidget(b)
        self.filas = QCheckBox(t("Incluir los parámetros y las filas devueltas"))
        self.caja.addWidget(self.filas)
        self.caja.addWidget(etiqueta(t("Las consultas pueden llevar datos personales aunque no incluyas las filas. Revisa el fichero antes de enviarlo."), tenue=True))
        self.caja.addLayout(fila(None, boton(t("Cancelar"), self.reject), boton(t("Guardar como…"), self.accept, True)))


class ColorNivel(QSyntaxHighlighter):
    def __init__(self, documento, c):
        super().__init__(documento)
        self.c = c

    def highlightBlock(self, texto):
        self.setFormat(0, 19, QColor(self.c["tenue"]))
        color = {"ERROR": "error", "AVISO": "lenta", "INFO": "acento"}.get(registro.nivel(texto), "tenue")
        self.setFormat(20, 7, QColor(self.c[color]))


class Interruptor(QAbstractButton):
    def __init__(self, c, activo):
        super().__init__(checkable=True, checked=activo, cursor=Qt.CursorShape.PointingHandCursor)
        self.c = c
        self.setFixedSize(46, 26)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        si = self.isChecked()
        p.setPen(QColor(self.c["tinta" if self.hasFocus() else "acento" if si else "borde"]))
        p.setBrush(QColor(self.c["acento" if si else "control"]))
        p.drawRoundedRect(QRectF(1.5, 1.5, 43, 23), 11.5, 11.5)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(self.c["fondo" if si else "borde"]))
        p.drawEllipse(QRectF(26 if si else 6, 6, 14, 14))


class DialogoDiagnostico(Dialogo):
    FILTROS = [("Todo", ""), ("Info", "INFO"), ("Avisos", "AVISO"), ("Errores", "ERROR")]
    MAXIMO = 20000  # líneas a la vista; el recuento las cuenta todas

    def __init__(self, ventana):
        super().__init__(ventana, f"{t('Diagnóstico')} · TrazaViva {VERSION}", 960, 640)
        # Ventana independiente: puede quedar detrás de la principal, minimizarse y maximizarse.
        self.setParent(None, Qt.WindowType.Window)
        self.setWindowIcon(ventana.windowIcon())
        self.lineas, self.vistas, self.leido, self.hay = [], [], 0, None

        self.si = Interruptor(ventana.c, registro.activo)
        self.si.setAccessibleName(t("Log de diagnóstico"))
        self.si.toggled.connect(self.cambiar)
        self.titulo, self.que = etiqueta(fuerte=True), etiqueta(tenue=True)
        ruta = QLineEdit(str(registro.RUTA), readOnly=True, objectName="ruta", accessibleName=t("Archivo"))
        ruta.setCursorPosition(0)
        ruta.setTextMargins(-2, 0, 0, 0)  # alineada con los textos de encima
        textos = QVBoxLayout()
        textos.setSpacing(2)
        for x in (self.titulo, self.que, ruta):
            textos.addWidget(x)
        self.carpeta = boton(t("Abrir carpeta"), lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(registro.RUTA.parent))))
        self.vaciar = boton(t("Vaciar log"), self.vaciado)
        tarjeta = QFrame(objectName="tarjeta")
        dentro = QHBoxLayout(tarjeta)
        dentro.setContentsMargins(16, 12, 16, 12)
        dentro.setSpacing(14)
        dentro.addWidget(self.si)
        dentro.addLayout(textos, 1)
        dentro.addWidget(self.carpeta)
        dentro.addWidget(self.vaciar)
        self.caja.addWidget(tarjeta)

        self.filtros = QButtonGroup(self)
        segmento = QFrame(objectName="segmento")
        botones = QHBoxLayout(segmento)
        botones.setContentsMargins(3, 3, 3, 3)
        botones.setSpacing(2)
        for n, (texto, _) in enumerate(self.FILTROS):
            b = QToolButton(text=t(texto), checkable=True, checked=n == 0)
            self.filtros.addButton(b, n)
            botones.addWidget(b)
        self.q = QLineEdit(placeholderText=t("Buscar en el log"), clearButtonEnabled=True)
        self.q.addAction(icono("lupa", ventana.c["tenue"]), QLineEdit.ActionPosition.LeadingPosition)
        self.seguir = QCheckBox(t("Seguir en directo"), checked=True)
        self.copia = boton(t("Copiar"), self.copiar)
        self.guarda = boton(t("Guardar como…"), self.guardar)
        barra = fila(segmento, self.q, self.seguir, self.copia, self.guarda)
        barra.setStretch(1, 1)
        self.caja.addLayout(barra)

        self.texto = QPlainTextEdit(readOnly=True, lineWrapMode=QPlainTextEdit.LineWrapMode.NoWrap, objectName="log",
                                    maximumBlockCount=self.MAXIMO, accessibleName=t("Contenido del log"))
        self.texto.setFont(ventana.vista.fuente)
        self.texto.setStyleSheet(f"font-family: '{ventana.vista.fuente.family()}';")
        self.color = ColorNivel(self.texto.document(), ventana.c)
        self.caja.addWidget(self.texto, 1)
        self.info = etiqueta(tenue=True)
        self.caja.addWidget(self.info)
        self.caja.addWidget(etiqueta(t("El log puede incluir nombres de carpetas, de archivos y de aplicaciones. Nunca guarda el contenido de tus ficheros, lo que buscas ni las consultas ODBC."), aviso=True))

        self.moviendo = False
        self.texto.verticalScrollBar().valueChanged.connect(self.movido)
        self.filtros.idToggled.connect(lambda _, si: self.filtrar() if si else None)
        self.q.textChanged.connect(self.filtrar)
        self.seguir.toggled.connect(lambda si: self.al_final() if si else None)
        self.reloj = QTimer(self, interval=1000, timeout=self.leer)
        self.reloj.start()
        self.leer()
        self.q.setFocus()

    # --- lectura: solo lo añadido desde la última vez ---
    def leer(self):
        nuevas, hay = [], True
        try:
            with registro.RUTA.open("rb") as f:
                if f.seek(0, 2) < self.leido:  # vaciado, o empezado de nuevo al llegar a su límite
                    self.lineas, self.leido = [], 0
                    self.filtrar()
                f.seek(self.leido)
                datos = f.read()
            fin = datos.rfind(b"\n") + 1
            self.leido += fin
            nuevas = datos[:fin].decode("utf-8", "replace").splitlines()
        except OSError:
            hay = False
            if self.lineas:
                self.lineas, self.leido = [], 0
                self.filtrar()
        if nuevas:
            self.lineas += nuevas
            self.anadir(nuevas)
        if nuevas or hay != self.hay:
            self.hay = hay
            self.pintar()

    def filtrar(self):
        self.vistas = []
        self.texto.clear()
        self.anadir(self.lineas)
        self.pintar()

    def anadir(self, lineas):
        q, nivel = self.q.text().lower(), self.FILTROS[self.filtros.checkedId()][1]
        ver = [x for x in lineas if (not nivel or registro.nivel(x) == nivel) and q in x.lower()]
        self.vistas += ver
        if ver:
            barra = self.texto.verticalScrollBar()
            donde, self.moviendo = barra.value(), True
            self.texto.appendPlainText("\n".join(ver[-self.MAXIMO:]))
            barra.setValue(barra.maximum() if self.seguir.isChecked() else donde)
            self.moviendo = False

    def movido(self, valor):
        """Al subir para leer algo se deja de seguir, para que las líneas nuevas no lo quiten de la vista."""
        if not self.moviendo and valor < self.texto.verticalScrollBar().maximum():
            self.seguir.setChecked(False)

    def al_final(self):
        barra = self.texto.verticalScrollBar()
        barra.setValue(barra.maximum())

    def pintar(self):
        self.titulo.setText(t("Log activado") if registro.activo else t("Log desactivado"))
        self.que.setText(t("Se está apuntando todo lo que hace la aplicación. Desactívalo al terminar.") if registro.activo
                         else t("Solo se apuntan los arranques y los errores. Actívalo solo cuando haga falta.") if self.hay
                         else t("No se apunta nada. Actívalo solo cuando haga falta: entonces se crea la carpeta log."))
        for b in (self.carpeta, self.vaciar):
            b.setEnabled(bool(self.hay))
        for b in (self.copia, self.guarda):
            b.setEnabled(bool(self.vistas))
        self.texto.setPlaceholderText(t("Ninguna línea cumple la búsqueda.") if self.lineas else t("El log está vacío.") if self.hay else "")
        self.info.setText(" · ".join((contar(len(self.lineas), " registro", " registros"),
                                      t("mostrando ") + numero(min(len(self.vistas), self.MAXIMO)), tamano(self.leido))))

    # --- acciones ---
    def cambiar(self, si):
        self.v.activar_log(si)
        self.leer()
        self.pintar()

    def vaciado(self):
        if self.vaciar.text() == t("Vaciar log"):
            self.vaciar.setText(t("Confirmar vaciado"))
            return
        self.vaciar.setText(t("Vaciar log"))
        try:
            registro.RUTA.write_text("", encoding="utf-8")
        except OSError as e:
            self.info.setText(str(e))
            return
        self.leer()

    def copiar(self):
        QApplication.clipboard().setText("\n".join(self.vistas))
        self.info.setText(t("Copiado"))

    def guardar(self):
        nombre = time.strftime("trazaviva-log_%Y-%m-%d_%H%M.txt")
        ruta, _ = QFileDialog.getSaveFileName(self, t("Guardar como…"), str(Path.home() / nombre), t("Ficheros de texto") + " (*.txt)")
        if not ruta:
            return
        try:
            Path(ruta).write_text("\n".join(self.vistas) + "\n", encoding="utf-8-sig")
            self.info.setText(t("Guardado: ") + ruta)
        except OSError as e:
            QMessageBox.warning(self, "TrazaViva", t("No se ha podido guardar: ") + str(e))

    def estado(self):
        return self.q.text(), self.filtros.checkedId(), self.seguir.isChecked()

    def poner_estado(self, estado):
        self.q.setText(estado[0])
        self.filtros.button(estado[1]).setChecked(True)
        self.seguir.setChecked(estado[2])
