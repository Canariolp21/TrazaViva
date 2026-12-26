"""Vista del texto: dibuja solo lo que se ve, para poder con ficheros de cientos de miles de líneas."""
import time

from PySide6.QtCore import QPoint, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QFontDatabase, QFontMetricsF, QKeySequence, QPainter
from PySide6.QtWidgets import QAbstractScrollArea, QApplication, QPushButton

from .documento import cabecera_odbc, encaja
from .estilo import tinta_sobre
from .textos import numero, t

MARGEN = 12
FRANJA = 9  # ancho de las marcas junto a la barra
CERCA = 1000  # líneas: al subir y quedar menos por encima, se carga lo anterior


def fuente(puntos):
    familias = QFontDatabase.families()
    f = QFont(next((x for x in ("Cascadia Mono", "Consolas", "DejaVu Sans Mono") if x in familias), "monospace"), puntos)
    f.setStyleHint(QFont.StyleHint.Monospace)
    f.setKerning(False)
    return f


def columna(linea, i):
    """Columna en pantalla del carácter i, contando los tabuladores."""
    return len(linea[:i].expandtabs(4)) if "\t" in linea else i


class Vista(QAbstractScrollArea):
    elegida = Signal(int)       # línea ODBC en la que se ha hecho clic
    desplazada = Signal()

    def __init__(self, ventana):
        super().__init__(ventana)
        self.v = ventana        # de aquí salen los colores, las reglas y la búsqueda
        self.doc = None
        self.setFrameShape(QAbstractScrollArea.Shape.NoFrame)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.viewport().setCursor(Qt.CursorShape.IBeamCursor)
        self.setAccessibleName(t("Contenido del fichero"))
        self.final = QPushButton(self.viewport())
        self.final.setCursor(Qt.CursorShape.ArrowCursor)
        self.final.clicked.connect(self.ir_al_final)
        self.final.hide()
        self._ajustando = False
        self._seleccionando = False
        self._pulsado = None
        self.poner_letra(ventana.aj.letra)
        self.verticalScrollBar().valueChanged.connect(self._movida)
        self._apagar = QTimer(self, singleShot=True, interval=1050, timeout=self.viewport().update)

    def poner_letra(self, puntos):
        self.fuente = fuente(puntos)
        m = QFontMetricsF(self.fuente)
        self.cw = m.horizontalAdvance("M" * 100) / 100
        self.rh = round(m.height() * 1.35)
        self.base = (self.rh - m.height()) / 2 + m.ascent()
        self.refrescar()

    def mostrar(self, doc):
        self.doc = doc
        self.horizontalScrollBar().setValue(0)
        self.refrescar()

    # --- medidas ---
    def cabecera(self):
        return self.rh if self.doc and self.doc.odbc else 0

    def filas(self):
        return max(1, (self.viewport().height() - self.cabecera()) // self.rh)

    def cifras(self):
        return len(str(max(1000, self.doc.total_lineas() if self.doc else 0)))

    def numero_linea(self, i):
        return self.doc.numero_linea(i)

    def canal(self):
        return MARGEN + self.cifras() * self.cw + (13 * self.cw if self.doc and self.doc.odbc else 0) + MARGEN

    def refrescar(self):
        if not self.doc:
            return
        self._ajustando = True
        d, barra = self.doc, self.verticalScrollBar()
        tope = max(0, len(d.lineas) - self.filas())
        barra.setPageStep(self.filas())
        barra.setRange(0, tope)
        if d.seguir:
            d.arriba, d.debajo = tope, 0
        barra.setValue(min(d.arriba, tope))
        a = barra.value()
        largo = max((columna(x, len(x)) for x in d.lineas[a:a + self.filas() + 1]), default=0)
        h = self.horizontalScrollBar()
        cabe = int((self.viewport().width() - self.canal() - FRANJA) / self.cw)
        h.setPageStep(max(1, cabe))
        h.setRange(0, max(h.value(), largo - cabe + 2 if largo > cabe else 0))
        self._ajustando = False
        self.final.setVisible(not d.seguir and tope > 0)
        self.final.setText(t("Ir al final") + (f" ({numero(d.debajo)})" if d.debajo else ""))
        self.final.adjustSize()
        self.final.move(self.viewport().width() - self.final.width() - 24, self.viewport().height() - self.final.height() - 14)
        if time.monotonic() - d.nuevas[1] < 1 and not self._apagar.isActive():
            self._apagar.start()
        self.viewport().update()

    def _movida(self, valor):
        if self._ajustando or not self.doc:
            return
        self.doc.arriba = valor
        self.doc.seguir = valor >= self.verticalScrollBar().maximum()
        self.refrescar()
        self.desplazada.emit()
        if valor < CERCA and self.doc is self.v.doc:  # en el panel de filtro, no
            self.v.cargar_previo()

    def ir_al_final(self):
        self.doc.seguir = True
        self.refrescar()
        self.desplazada.emit()

    def ir_a(self, i):
        """Marca la línea i y la deja a la vista, con la coincidencia dentro del ancho visible."""
        d = self.doc
        d.actual, d.seguir = i, False
        if not d.arriba <= i < d.arriba + self.filas():
            d.arriba = max(0, i - self.filas() // 2)
        self.refrescar()
        rx = self.v.rx
        m = rx.search(d.lineas[i]) if rx else None
        if m:
            c, h = columna(d.lineas[i], m.start()), self.horizontalScrollBar()
            if not h.value() <= c < h.value() + h.pageStep() - 4:
                h.setMaximum(max(h.maximum(), c))
                h.setValue(max(0, c - 20))
        self.viewport().update()

    # --- dibujo ---
    def paintEvent(self, _e):
        p = QPainter(self.viewport())
        c, d = self.v.c, self.doc
        p.fillRect(self.viewport().rect(), QColor(c["fondo"]))
        if not d:
            return
        p.setFont(self.fuente)
        ancho, x0, dx = self.viewport().width(), self.canal(), self.horizontalScrollBar().value()
        visibles = int((ancho - x0) / self.cw) + 2
        arriba, reglas = self.verticalScrollBar().value(), self.v.reglas_activas()
        reciente = time.monotonic() - d.nuevas[1] < 1
        texto = QRectF(x0, 0, ancho - x0 - FRANJA, self.viewport().height())
        for i in range(arriba, min(len(d.lineas), arriba + self.filas() + 1)):
            y, linea, actual = self.cabecera() + (i - arriba) * self.rh, d.lineas[i], i == d.actual
            regla = None if actual else next((r for r in reglas if r["linea"] and encaja(r["rx"], linea)), None)
            fondo = c["nueva"] if actual else regla["color"] if regla else c["nueva"] if reciente and i >= d.nuevas[0] else None
            if fondo:
                p.fillRect(QRectF(0, y, ancho - FRANJA, self.rh), QColor(fondo))
            tinta = tinta_sobre(regla["color"]) if regla else c["tinta"]
            p.setPen(QColor(tinta if regla else c["tenue"]))
            n, cifras = str(self.numero_linea(i) or ""), self.cifras()
            p.drawText(QPoint(round(MARGEN + (cifras - len(n)) * self.cw), round(y + self.base)), n)
            if d.odbc:
                self._marcas_odbc(p, d.llamadas[i], MARGEN + (cifras + 1) * self.cw, y)
            p.save()
            p.setClipRect(texto)
            self._linea(p, i, linea, x0, y, dx, visibles, tinta, actual, reglas)
            p.restore()
        if d.odbc:
            p.fillRect(QRectF(0, 0, ancho, self.rh), QColor(c["suave"]))
            p.setPen(QColor(c["tenue"]))
            p.setClipRect(texto)
            p.drawText(QPoint(round(x0), round(self.base)), cabecera_odbc(d.odbc == "todas")[dx:dx + visibles])
            p.setClipping(False)
        self._franja(p, reglas)

    def _linea(self, p, i, linea, x0, y, dx, visibles, tinta, actual, reglas):
        capas = [(r["rx"], r["color"]) for r in reglas if not r["linea"]]
        if self.v.rx:
            capas.append((self.v.rx, "#ff9d2e" if actual else self.v.aj.color))
        visible = linea.expandtabs(4)
        trozos = []
        for rx, color in capas:
            for k, m in enumerate(rx.finditer(linea)):
                if k > 500:
                    break
                a, b = columna(linea, m.start()), columna(linea, m.end())
                if b > a and b > dx and a < dx + visibles:
                    trozos.append((a, b, color))
        sel = self._en_seleccion(i, linea)
        for a, b, color in trozos:
            p.fillRect(QRectF(x0 + (a - dx) * self.cw, y + 2, (b - a) * self.cw, self.rh - 4), QColor(color))
        if sel:
            p.fillRect(QRectF(x0 + (sel[0] - dx) * self.cw, y, max(.4, sel[1] - sel[0]) * self.cw, self.rh), QColor(self.v.c["acento"]))
            trozos.append((*sel, None))
        p.setPen(QColor(tinta))
        # Cada tramo se dibuja en su columna, para que los resaltados cuadren siempre con el texto.
        p.drawText(QPoint(round(x0), round(y + self.base)), visible[dx:dx + visibles])
        for a, b, color in trozos:
            a = max(a, dx)
            tinta_trozo = tinta_sobre(color) if color else self.v.c["fondo"]
            if tinta_trozo != tinta and b > a:
                fila = QRectF(x0 + (a - dx) * self.cw, y, (b - a) * self.cw, self.rh)
                p.save()
                p.setClipRect(fila, Qt.ClipOperation.IntersectClip)
                p.setPen(QColor(tinta_trozo))
                p.drawText(QPoint(round(x0), round(y + self.base)), visible[dx:dx + visibles])
                p.restore()

    def _marcas_odbc(self, p, d, x, y):
        c = self.v.c
        for si, texto, fondo, tinta, ancho in (
                (self.v.es_lenta(d), t("Lenta"), c["fondo_lenta"], c["lenta"], 6),
                (self.v.es_repetida(d), "×" + str(d["racha"]["n"] if d["racha"] else ""), c["fondo_rep"], c["rep"], 5)):
            if si:
                r = QRectF(x, y + 2, ancho * self.cw - 3, self.rh - 4)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(fondo))
                p.drawRoundedRect(r, 3, 3)
                p.setPen(QColor(tinta))
                p.drawText(r, Qt.AlignmentFlag.AlignCenter, texto)
            x += (ancho + .5) * self.cw

    def _franja(self, p, reglas):
        """Dónde están las coincidencias en todo el fichero, junto a la barra de desplazamiento."""
        n, x, alto = len(self.doc.lineas), self.viewport().width() - FRANJA + 1, self.viewport().height() - self.cabecera() - 3
        if not n:
            return
        color = "#e0b400" if self.v.aj.color == "#ffe14d" else self.v.aj.color
        for lista, tono in [(self.v.escaneo_regla(r).aciertos, r["color"]) for r in reglas] + (
                [(self.v.escaneo_busqueda().aciertos, color)] if self.v.rx else []):
            for i in lista[::max(1, len(lista) // 200)]:
                p.fillRect(QRectF(x, self.cabecera() + i / n * alto, FRANJA - 2, 3), QColor(tono))
        if self.doc.actual is not None:
            p.fillRect(QRectF(x, self.cabecera() + self.doc.actual / n * alto, FRANJA - 2, 3), QColor("#ff7a00"))

    # --- selección y teclado ---
    def _en_seleccion(self, i, linea):
        s = self.doc.seleccion
        if not s:
            return None
        (l1, c1), (l2, c2) = sorted(s)
        if not l1 <= i <= l2 or s[0] == s[1]:
            return None
        return (columna(linea, c1) if i == l1 else 0, columna(linea, c2) if i == l2 else columna(linea, len(linea)) + 1)

    def _posicion(self, punto):
        d = self.doc
        i = self.verticalScrollBar().value() + int((punto.y() - self.cabecera()) // self.rh)
        i = max(0, min(len(d.lineas) - 1, i))
        linea = d.lineas[i]
        col = max(0, round((punto.x() - self.canal()) / self.cw) + self.horizontalScrollBar().value())
        if "\t" in linea:
            return i, next((k for k in range(len(linea) + 1) if columna(linea, k) >= col), len(linea))
        return i, min(col, len(linea))

    def mousePressEvent(self, e):
        if e.button() != Qt.MouseButton.LeftButton or not self.doc or not self.doc.lineas or e.position().y() < self.cabecera():
            return
        pos = self._posicion(e.position())
        if e.modifiers() & Qt.KeyboardModifier.ShiftModifier and self.doc.seleccion:
            self.doc.seleccion = (self.doc.seleccion[0], pos)
        else:
            self.doc.seleccion = (pos, pos)
        self._pulsado = e.position()
        self._seleccionando = True
        self.viewport().update()

    def mouseMoveEvent(self, e):
        if not self._seleccionando or not self.doc.seleccion or not self.doc.lineas:
            return
        self.doc.seleccion = (self.doc.seleccion[0], self._posicion(e.position()))
        if self.doc.seleccion[0] != self.doc.seleccion[1]:
            if self.doc.seguir:
                self.doc.seguir = False  # que no se mueva el texto mientras se selecciona
                self.desplazada.emit()
        y, barra = e.position().y(), self.verticalScrollBar()
        if y < self.cabecera() or y > self.viewport().height():
            barra.setValue(barra.value() + (1 if y > 0 else -1) * 2)
        self.viewport().update()

    def mouseReleaseEvent(self, e):
        if not self._seleccionando:
            return
        self._seleccionando = False
        if self.doc.odbc and self.doc.lineas and (e.position() - self._pulsado).manhattanLength() < 5:
            self.elegida.emit(self._posicion(e.position())[0])

    def mouseDoubleClickEvent(self, e):
        if not self.doc or not self.doc.lineas or self.doc.odbc:
            return
        i, c = self._posicion(e.position())
        linea = self.doc.lineas[i]
        a = b = c
        while a > 0 and (linea[a - 1].isalnum() or linea[a - 1] == "_"):
            a -= 1
        while b < len(linea) and (linea[b].isalnum() or linea[b] == "_"):
            b += 1
        self.doc.seleccion = ((i, a), (i, b))
        self.viewport().update()

    def texto_seleccionado(self):
        s = self.doc and self.doc.seleccion
        if not s or s[0] == s[1]:
            return ""
        (l1, c1), (l2, c2) = sorted(s)
        lineas = self.doc.lineas[l1:l2 + 1]
        if not lineas:
            return ""
        if l1 == l2:
            return lineas[0][c1:c2]
        return "\n".join([lineas[0][c1:], *lineas[1:-1], lineas[-1][:c2]])

    def keyPressEvent(self, e):
        d, barra = self.doc, self.verticalScrollBar()
        if not d or not d.lineas:
            return super().keyPressEvent(e)
        K = Qt.Key
        if e.matches(QKeySequence.StandardKey.Copy):
            if texto := self.texto_seleccionado():
                QApplication.clipboard().setText(texto)
        elif e.matches(QKeySequence.StandardKey.SelectAll):
            d.seleccion = ((0, 0), (len(d.lineas) - 1, len(d.lineas[-1])))
            self.viewport().update()
        elif d.odbc and e.key() in (K.Key_Up, K.Key_Down):
            i = len(d.lineas) - 1 if d.actual is None else d.actual + (1 if e.key() == K.Key_Down else -1)
            self.elegida.emit(max(0, min(len(d.lineas) - 1, i)))
        elif e.key() == K.Key_Home:
            barra.setValue(0)
        elif e.key() == K.Key_End:
            self.ir_al_final()
        else:
            super().keyPressEvent(e)

    def wheelEvent(self, e):
        if e.modifiers() & Qt.KeyboardModifier.ControlModifier:
            self.v.cambiar_letra(1 if e.angleDelta().y() > 0 else -1)
        else:
            super().wheelEvent(e)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.refrescar()

    def scrollContentsBy(self, _dx, _dy):
        self.viewport().update()


class VistaFiltro(Vista):
    """El panel de filtro: las líneas que cumplen, con el número que tienen en el fichero."""

    def __init__(self, ventana):
        super().__init__(ventana)
        self.setAccessibleName(t("Líneas filtradas"))

    def cifras(self):
        return len(str(max(1000, self.doc.doc.total_lineas() if self.doc else 0)))

    def numero_linea(self, i):
        return self.doc.doc.numero_linea(self.doc.numeros()[i])

    def refrescar(self):
        if self.doc:
            self.doc.recolocar()
        super().refrescar()

    def paintEvent(self, e):
        if self.doc and self.doc.descolocado():  # han llegado coincidencias por delante desde el último repaso
            self.refrescar()
        super().paintEvent(e)

    def _franja(self, p, reglas):
        pass  # aquí todas las líneas son coincidencias

    def mouseReleaseEvent(self, e):
        if not self._seleccionando:
            return
        self._seleccionando = False
        if self.doc.lineas and (e.position() - self._pulsado).manhattanLength() < 5:
            i = self._posicion(e.position())[0]
            self.elegida.emit(self.doc.numeros()[i])

    def keyPressEvent(self, e):
        d = self.doc
        if d and d.lineas and e.key() in (Qt.Key.Key_Up, Qt.Key.Key_Down):
            baja = e.key() == Qt.Key.Key_Down
            i = (0 if baja else len(d.lineas) - 1) if d.actual is None else d.actual + (1 if baja else -1)
            i = max(0, min(len(d.lineas) - 1, i))
            if not d.arriba <= i < d.arriba + self.filas():
                d.seguir, d.arriba = False, max(0, i - self.filas() // 2)
            self.elegida.emit(d.numeros()[i])
        else:
            super().keyPressEvent(e)
