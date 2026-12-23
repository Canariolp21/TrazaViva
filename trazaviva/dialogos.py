"""Ventanas de ODBC, reglas de color, ayuda, guardado y diagnóstico."""
import time

from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import QColor, QDesktopServices, QSyntaxHighlighter, QTextCharFormat
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QButtonGroup, QCheckBox, QColorDialog, QComboBox, QDialog, QFrame,
                               QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMenu, QPlainTextEdit, QPushButton,
                               QRadioButton, QScrollArea, QTableWidget, QTableWidgetItem, QToolButton, QVBoxLayout,
                               QWidget)

from . import VERSION, registro
from .documento import compilar
from .estilo import PALETA, icono, muestra
from .odbc import Buscador
from .textos import contar, t, tamano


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
    EJEMPLOS = [("error|warn", "Líneas con «error» o con «warn»"),
                ("error.*timeout", "«error» y, más adelante en la línea, «timeout»"),
                (r"\d{4,} ms", "Tiempos de 1.000 ms o más"), (r"\d{1,3}(\.\d{1,3}){3}", "Direcciones IP"),
                (r"\b1[0-4]:\d\d:\d\d", "Horas entre las 10:00 y las 14:59"),
                (r"^(?!.*debug).+", "Líneas que no contienen «debug»")]
    PIEZAS = [(".", "Un carácter cualquiera"), (".*", "Cualquier texto, o nada"), (r"\d", "Una cifra"),
              (r"\d+", "Un número de una o más cifras"), ("a|b", "Una cosa u otra"), ("[abc]", "Una de esas letras"),
              ("{3}", "Lo anterior, 3 veces seguidas"), ("?", "Lo anterior puede no estar"),
              ("^", "Principio de la línea"), ("$", "Final de la línea"),
              (r"\.", "Un punto tal cual (\\ anula el símbolo)"), (r"\b", "Límite de palabra")]

    def __init__(self, ventana):
        super().__init__(ventana, t("Ayuda sobre expresiones regulares"), 640, 640)
        self.caja.addWidget(etiqueta(t("Buscar con expresiones regulares"), titulo=True))
        self.caja.addWidget(etiqueta(t("Escribe un patrón en el buscador y se resaltará todo lo que encaje. Con Intro vas a la coincidencia siguiente y con Mayús+Intro a la anterior. El botón")
                                     + " <b>.*</b> " + t("activa o desactiva las expresiones regulares: desactívalo para buscar el texto tal cual.")))
        dentro = QWidget()
        lista = QVBoxLayout(dentro)
        lista.setSpacing(4)
        lista.setContentsMargins(0, 0, 6, 0)
        mono = ventana.vista.fuente.family()
        for titulo, datos, accion in ((t("Ejemplos: haz clic en uno para buscarlo"), self.EJEMPLOS, self.ejemplo),
                                      (t("Piezas: haz clic en una para añadirla a tu búsqueda"), self.PIEZAS, ventana.insertar)):
            lista.addWidget(etiqueta(titulo, fuerte=True))
            for codigo, texto in datos:
                b = QPushButton(codigo.replace("&", "&&"))
                b.setStyleSheet(f"font-family: '{mono}', Consolas; text-align: left;")
                b.setFixedWidth(210)
                b.setAutoDefault(False)
                b.clicked.connect(lambda _=0, c=codigo, a=accion: a(c))
                f = fila(b, etiqueta(t(texto)))
                f.setStretch(1, 1)
                lista.addLayout(f)
        lista.addStretch(1)
        zona = QScrollArea(widgetResizable=True, frameShape=QFrame.Shape.NoFrame)
        zona.setWidget(dentro)
        self.caja.addWidget(zona, 1)
        self.caja.addLayout(fila(None, boton(t("Cerrar"), self.close)))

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
        nivel = texto[20:27].strip()
        f = QTextCharFormat()
        f.setForeground(QColor(self.c["error"] if nivel == "ERROR" else self.c["lenta"] if nivel == "AVISO" else self.c["tenue"]))
        self.setFormat(0, 27, f)


class DialogoDiagnostico(Dialogo):
    def __init__(self, ventana):
        super().__init__(ventana, f"{t('Diagnóstico')} · TrazaViva {VERSION}", 560)
        self.caja.addWidget(etiqueta(t("Apunta en un archivo lo que hace la aplicación, para poder encontrar un fallo. Actívalo solo cuando haga falta.")))
        self.si = QCheckBox(checked=registro.activo)
        self.si.setStyleSheet("font-weight: 600;")
        self.si.toggled.connect(self.cambiar)
        self.que = etiqueta("", tenue=True)
        self.caja.addWidget(self.si)
        self.caja.addWidget(self.que)
        self.caja.addWidget(etiqueta(t("Archivo"), fuerte=True))
        ruta = etiqueta(str(registro.RUTA))
        ruta.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.caja.addWidget(ruta)
        self.info = etiqueta("", tenue=True)
        self.caja.addWidget(self.info)
        self.ver = boton(t("Ver log"), ventana.ver_log)
        self.carpeta = boton(t("Abrir carpeta"), lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(registro.RUTA.parent))))
        self.vaciar = boton(t("Vaciar log"), self.vaciado)
        self.caja.addLayout(fila(self.ver, self.carpeta, self.vaciar, None))
        self.caja.addWidget(etiqueta(t("El log no guarda el contenido de tus ficheros ni lo que buscas. Sí puede incluir nombres de carpetas y de archivos."), tenue=True))
        self.caja.addWidget(etiqueta(t("Al desactivarlo, el archivo se conserva y solo se siguen apuntando los arranques y los errores."), tenue=True))
        self.caja.addLayout(fila(None, boton(t("Cerrar"), self.accept, True)))
        self.reloj = QTimer(self, interval=1000, timeout=self.pintar)
        self.reloj.start()
        self.pintar()

    def cambiar(self, si):
        self.v.activar_log(si)
        self.pintar()

    def vaciado(self):
        if self.vaciar.text() == t("Vaciar log"):
            self.vaciar.setText(t("Confirmar vaciado"))
            return
        try:
            registro.RUTA.write_text("", encoding="utf-8")
        except OSError as e:
            self.info.setText(str(e))
        self.vaciar.setText(t("Vaciar log"))
        self.pintar()

    def pintar(self):
        self.si.setText(t("Log activado") if registro.activo else t("Log desactivado"))
        self.que.setText(t("Se está apuntando todo lo que hace la aplicación") if registro.activo else t("Pulsa el interruptor para activarlo"))
        hay = registro.RUTA.exists()
        for b in (self.ver, self.carpeta, self.vaciar):
            b.setEnabled(hay)
        self.info.setText(t("Tamaño: ") + tamano(registro.RUTA.stat().st_size) if hay
                          else t("Todavía no existe. La carpeta log se crea al activarlo."))


class VisorLog(Dialogo):
    def __init__(self, ventana):
        super().__init__(ventana, t("Visor del log"), 860, 560)
        # Ventana independiente: puede quedar detrás de la principal, minimizarse y maximizarse.
        self.setParent(None, Qt.WindowType.Window)
        self.setWindowIcon(ventana.windowIcon())
        self.q = QLineEdit(placeholderText=t("Buscar en el log"))
        self.nivel = QComboBox(accessibleName=t("Nivel"))
        for texto, dato in (("Todos los niveles", ""), ("Errores", "ERROR"), ("Avisos", "AVISO"), ("Información", "INFO"), ("Detalle", "DETALLE")):
            self.nivel.addItem(t(texto), dato)
        self.caja.addLayout(fila(self.q, self.nivel))
        self.texto = QPlainTextEdit(readOnly=True, lineWrapMode=QPlainTextEdit.LineWrapMode.NoWrap)
        self.texto.setFont(ventana.vista.fuente)
        self.texto.setStyleSheet(f"font-family: '{ventana.vista.fuente.family()}';")
        self.color = ColorNivel(self.texto.document(), ventana.c)
        self.caja.addWidget(self.texto, 1)
        self.nota = etiqueta("", tenue=True)
        pie = fila(self.nota, boton(t("Copiar"), self.copiar), boton(t("Cerrar"), self.accept, True))
        pie.setStretch(0, 1)
        self.caja.addLayout(pie)
        self.antes = None
        self.q.textChanged.connect(self.pintar)
        self.nivel.currentIndexChanged.connect(self.pintar)
        self.reloj = QTimer(self, interval=1000, timeout=self.pintar)
        self.reloj.start()
        self.pintar()

    def pintar(self):
        try:
            lineas = registro.RUTA.read_text(encoding="utf-8", errors="replace").splitlines()[-20000:]
        except OSError:
            lineas = []
        q, nivel = self.q.text().lower(), self.nivel.currentData()
        ver = [x for x in lineas if (not nivel or x[20:27].strip() == nivel) and q in x.lower()]
        texto = "\n".join(ver)
        if texto != self.antes:
            barra = self.texto.verticalScrollBar()
            abajo, donde = self.antes is None or barra.value() >= barra.maximum(), barra.value()
            self.antes = texto
            self.texto.setPlainText(texto)
            barra.setValue(barra.maximum() if abajo else donde)
            self.nota.setText(contar(len(ver), " línea", " líneas") if ver else
                              t("Ninguna línea cumple la búsqueda.") if lineas else t("El log está vacío."))

    def estado(self):
        return self.q.text(), self.nivel.currentIndex()

    def poner_estado(self, estado):
        self.q.setText(estado[0])
        self.nivel.setCurrentIndex(estado[1])

    def copiar(self):
        QApplication.clipboard().setText(self.antes or "")
        self.nota.setText(t("Copiado"))
