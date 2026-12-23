"""Interpreta lo que anota recursos/agente.c dentro de la aplicación seguida."""
import struct

MAX_TEXTO = 500
FUNCIONES = ("DriverConnect", "BrowseConnect", "Connect", "Disconnect", "Prepare", "ExecDirect", "Execute", "Tables", "Columns",
             "PrimaryKeys", "Statistics", "Procedures", "EndTran", "Transact", "Cancel")  # las que se enseñan
CON_SQL = ("Prepare", "ExecDirect")
CON_FILAS = FUNCIONES[5:12]
LLAMADA, NOMBRE, FILA, VALOR, TOTAL, CIERRE, AFECTADAS, FIN_ESPERA, ERROR_FETCH, OLVIDO = range(1, 11)
NUMEROS = {4: "i", -16: "i", -18: "I", 5: "h", -15: "h", -17: "H", 8: "d", -7: "B", -28: "B", -6: "b", -26: "b", -25: "q", -27: "Q"}
BIEN = (0, 1, 100)


class Sentencia:
    def __init__(self):
        self.sql, self.nombres, self.espera = "", {}, None
        self.cerrar()

    def cerrar(self):
        self.k, self.filas, self.n, self.vista, self.mandadas = 0, [], 0, False, False


def dato(tipo, estado, ind, b, ansi):
    """Texto de un valor según su tipo C de ODBC; None si es nulo."""
    if estado == 1:
        return None
    if estado == 2:
        return "…"
    if tipo in (1, -8):
        s = b.decode("utf-16-le" if tipo == -8 else ansi, "replace")
        return s[:MAX_TEXTO] + "…" if len(s) > MAX_TEXTO else s
    if tipo == -2:
        return ("0x" + b.hex() + ("…" if ind > 32 else "")) if b else ""
    try:
        if tipo in NUMEROS:
            return str(struct.unpack("<" + NUMEROS[tipo], b)[0]).removesuffix(".0")
        if tipo == 7:
            return f"{struct.unpack('<f', b)[0]:.7g}"
        if tipo in (9, 91):
            return "{}-{:02}-{:02}".format(*struct.unpack("<hHH", b))
        if tipo in (10, 92):
            return "{:02}:{:02}:{:02}".format(*struct.unpack("<HHH", b))
        if tipo in (11, 93):
            *f, n = struct.unpack("<hHHHHHI", b)
            return "{}-{:02}-{:02} {:02}:{:02}:{:02}".format(*f) + (f".{n:09}".rstrip("0") if n else "")
    except struct.error:
        return "(?)"  # la dirección no se podía leer
    return f"(tipo {tipo})"


class Interprete:
    """Convierte las anotaciones de una aplicación en llamadas y en cambios de sus filas."""

    def __init__(self, ansi="utf-8"):
        self.ansi, self.k, self.sentencias = ansi, 0, {}

    def _lee(self, formato):
        v = struct.unpack_from("<" + formato, self.b, self.i)
        self.i += struct.calcsize("<" + formato)
        return v

    def _bloque(self):
        n, = self._lee("i")
        if n < 0:
            return None
        self.i += n
        return self.b[self.i - n:self.i]

    def _texto(self, w):
        return (self._bloque() or b"").decode("utf-16-le" if w else self.ansi, "replace")

    def _error(self, r):
        s = self._bloque()
        return None if r in BIEN else (s or b"").decode("utf-16-le", "replace")

    def _dato(self):
        tipo, estado, ind = self._lee("hBi")
        b = self._bloque()
        return tipo, dato(tipo, estado, ind, b or b"", self.ansi)

    def _emitir(self, h, fn, t0, us, info, params=(), error=None):
        self.k += 1
        self.salida.append({"k": self.k, "fn": fn, "t": t0 // 1000, "ms": us / 1000, "info": info, "params": list(params),
                            "h": hex(h), "error": error})
        return self.k

    def _filas(self, s):
        if not s.k or not (s.vista or s.n):
            return
        d = {"upd": 1, "k": s.k, "n": s.n}
        if not s.mandadas:  # pasadas las que se enseñan, solo cambia el total
            s.mandadas = s.n > len(s.filas)
            ancho = max((max(f, default=0) for f in s.filas), default=0)
            d["cols"] = [s.nombres.get(i) or str(i) for i in range(1, max(ancho, *s.nombres, 0) + 1)]
            d["filas"] = [[f.get(i, "") for i in range(1, ancho + 1)] for f in s.filas]
        self.salida.append(d)

    def procesar(self, b):
        self.b, self.i, self.salida = b, 0, []
        cambiadas = set()
        while self.i < len(b):
            que, h = self._lee("BQ")
            if que == OLVIDO:
                self.sentencias.pop(h, None)
                cambiadas.discard(h)
                continue
            s = self.sentencias.get(h) or self.sentencias.setdefault(h, Sentencia())
            if que == LLAMADA:
                self._llamada(h, s)
            elif que == NOMBRE:
                c, w = self._lee("hB")
                s.nombres[c] = self._texto(w)
            elif que == FILA:
                s.filas.append({})
                s.n += 1
                s.vista = True
                cambiadas.add(h)
            elif que == VALOR:
                c, = self._lee("h")
                tipo, v = self._dato()
                if s.filas:
                    antes = s.filas[-1].get(c)
                    s.filas[-1][c] = (antes + v)[:MAX_TEXTO] if antes and v and tipo in (1, -8) else v
                    cambiadas.add(h)
            elif que == TOTAL:
                s.n, = self._lee("i")
                s.vista = True
                cambiadas.add(h)
            elif que == CIERRE:
                if h in cambiadas:
                    self._filas(s)
                    cambiadas.discard(h)
                s.cerrar()
            elif que == AFECTADAS:
                n, = self._lee("i")
                if s.k:
                    self.salida.append({"upd": 1, "k": s.k, "n": n})
            elif que == FIN_ESPERA:
                t1, r = self._lee("qh")
                error = self._error(r)
                if s.espera:
                    fn, t0, info, params = s.espera
                    s.espera = None
                    s.k = self._emitir(h, fn, t0, t1 - t0, info, params, error)
            elif que == ERROR_FETCH:
                t0, us = self._lee("qq")
                self._emitir(h, "Fetch", t0, us, s.sql, error=self._error(-1))
            else:
                raise ValueError(f"anotación {que}")
        for h in cambiadas:
            self._filas(self.sentencias[h])
        self.b = b""
        return self.salida

    def _llamada(self, h, s):
        f, w, t0, partes = self._lee("BBqB")
        fn = FUNCIONES[f]
        if fn in ("EndTran", "Transact"):
            info = "COMMIT" if self._bloque() == b"\0\0" else "ROLLBACK"
        else:
            textos = [self._texto(w) for _ in range(partes)]
            info = "DSN={}; UID={}".format(*textos) if fn == "Connect" else ".".join(filter(None, textos))
        params = []
        for _ in range(self._lee("h")[0]):
            num, salida = self._lee("hB")
            _, v = self._dato()
            params.append((num, "(OUT)" if salida else v))  # los de salida aún no tienen valor
        us, r = self._lee("qh")
        error = self._error(r)
        if fn in CON_SQL:
            s.sql, s.nombres = info, {}
        elif fn == "Execute":
            info = s.sql
        if r == 99:  # pide datos: se enseña cuando termina
            s.espera = fn, t0, info, params
            return
        k = self._emitir(h, fn, t0, us, info, params, error)
        if fn in CON_FILAS:
            s.k = k
