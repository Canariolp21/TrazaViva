"""Prueba pequeña: ver en vivo lo que hace una aplicación por ODBC.

Solo escribe en esta ventana: no guarda nada en disco ni envía nada.
Uso: prueba_odbc.py            lista las aplicaciones y deja elegir
     prueba_odbc.py PID        sigue esa aplicación
"""
import re
import sys
import time

import frida

AGENTE = r"""
const windows = Process.platform === 'windows';
const odbc = Process.getModuleByName(MODULO);
const abi = windows && Process.arch === 'ia32' ? 'stdcall' : 'default';
const corto = (p) => (p.toInt32() << 16) >> 16;
const dentro = {};   // llamadas ODBC en curso por hilo: el gestor se llama a sí mismo
const filas = {};    // filas leídas por sentencia
const sql = {};      // texto preparado por sentencia

function texto(p, n, ancho) {
  if (p.isNull()) return '';
  const largo = n < 0 ? -1 : n;
  if (ancho) return p.readUtf16String(largo);
  return windows ? p.readAnsiString(largo) : p.readUtf8String(largo);
}

const pDiag = odbc.findExportByName('SQLGetDiagRecW');
const diag = pDiag && new NativeFunction(pDiag, 'int16',
  ['int16', 'pointer', 'int16', 'pointer', 'pointer', 'pointer', 'int16', 'pointer'], abi);
function error(tipo, h) {
  if (!diag) return '';
  const estado = Memory.alloc(12), nativo = Memory.alloc(4), msg = Memory.alloc(1026), n = Memory.alloc(2);
  const r = diag(tipo, h, 1, estado, nativo, msg, 512, n);
  return r === 0 || r === 1 ? estado.readUtf16String() + ' ' + msg.readUtf16String() : '';
}

function cerrarFilas(h) {
  if (filas[h]) send({ fn: 'Fetch', r: 0, filas: filas[h], ms: 0, info: '' });
  delete filas[h];
}

// nombre: [tipo de handle, qué texto enseñar]
const FUNCIONES = {
  SQLDriverConnect: [2, (a, w) => texto(a[2], corto(a[3]), w)],
  SQLConnect: [2, (a, w) => 'DSN=' + texto(a[1], corto(a[2]), w)],
  SQLDisconnect: [2, null],
  SQLExecDirect: [3, (a, w) => texto(a[1], a[2].toInt32(), w)],
  SQLPrepare: [3, (a, w) => texto(a[1], a[2].toInt32(), w)],
  SQLExecute: [3, null],
  SQLEndTran: [0, (a) => (corto(a[2]) === 0 ? 'COMMIT' : 'ROLLBACK')],
  SQLFetch: [3, null], SQLFetchScroll: [3, null],
  SQLCloseCursor: [3, null], SQLFreeStmt: [3, null], SQLFreeHandle: [0, null],
};
const vistas = new Set();
let puestas = 0;
for (const nombre in FUNCIONES) {
  const [tipo, leer] = FUNCIONES[nombre];
  const lectura = nombre.startsWith('SQLFetch');
  const cierre = ['SQLCloseCursor', 'SQLFreeStmt', 'SQLFreeHandle'].includes(nombre);
  for (const sufijo of ['W', 'A', '']) {
    const p = odbc.findExportByName(nombre + sufijo);
    if (!p || vistas.has(p.toString())) continue;
    vistas.add(p.toString());
    Interceptor.attach(p, {
      onEnter(a) {
        const t = this.threadId;
        dentro[t] = (dentro[t] || 0) + 1;
        this.vale = dentro[t] === 1;
        if (!this.vale) return;
        this.h = nombre === 'SQLFreeHandle' || nombre === 'SQLEndTran' ? a[1] : a[0];
        this.tipo = tipo || corto(a[0]);
        try { this.info = leer ? leer(a, sufijo === 'W') : ''; } catch (e) { this.info = '(texto ilegible)'; }
        if (cierre && this.tipo === 3) {
          cerrarFilas(this.h);
          if (nombre === 'SQLFreeHandle') delete sql[this.h];
        }
        if (nombre === 'SQLExecDirect' || nombre === 'SQLExecute') cerrarFilas(this.h);
        if (nombre === 'SQLPrepare') sql[this.h] = this.info;
        if (nombre === 'SQLExecute') this.info = sql[this.h] || '(preparada antes de empezar)';
        this.t0 = Date.now();
      },
      onLeave(ret) {
        const ms = Date.now() - this.t0;
        const r = corto(ret);
        try {
          if (!this.vale || cierre) return;
          if (lectura && r >= 0) {
            if (r === 100) cerrarFilas(this.h); else filas[this.h] = (filas[this.h] || 0) + 1;
            return;
          }
          send({ fn: nombre.slice(3), r, ms, info: this.info, error: r === -1 ? error(this.tipo, this.h) : '' });
        } finally { dentro[this.threadId]--; }
      },
    });
    puestas++;
  }
}
send({ listo: puestas, arch: Process.arch });
"""

RESULTADOS = {0: "Success", 1: "Success", 100: "Success", 2: "Working", 99: "Need data"}


def sin_clave(texto):
    """Oculta la contraseña de una cadena de conexión."""
    return re.sub(r"(?i)\b(pwd|password)\s*=\s*(\{[^}]*\}?|[^;]*)", r"\1=***", texto)


def linea(m):
    info = " ".join((m.get("info") or "").split())
    if m["fn"].endswith("Connect"):
        info = sin_clave(info)
    if m.get("error"):
        info += "  >> " + " ".join(m["error"].split())
    return (f"{time.strftime('%H:%M:%S')}  {m['fn']:<14} {RESULTADOS.get(m['r'], 'Error'):<10} "
            f"{m.get('filas', ''):>6}  {m['ms'] / 1000:>8.3f}  {info}")


def aplicaciones():
    """Procesos de 32 y 64 bits que tienen cargado odbc32.dll: [(pid, nombre, bits)]."""
    import ctypes
    from ctypes import wintypes as w

    class Proceso(ctypes.Structure):
        _fields_ = [("dwSize", w.DWORD), ("cntUsage", w.DWORD), ("pid", w.DWORD),
                    ("heap", ctypes.c_size_t), ("modulo", w.DWORD), ("hilos", w.DWORD),
                    ("padre", w.DWORD), ("prioridad", w.LONG), ("flags", w.DWORD),
                    ("nombre", w.WCHAR * 260)]

    class Modulo(ctypes.Structure):
        _fields_ = [("dwSize", w.DWORD), ("id", w.DWORD), ("pid", w.DWORD), ("g", w.DWORD),
                    ("p", w.DWORD), ("base", ctypes.c_void_p), ("tam", w.DWORD),
                    ("h", w.HMODULE), ("nombre", w.WCHAR * 256), ("ruta", w.WCHAR * 260)]

    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateToolhelp32Snapshot.restype = w.HANDLE
    k.CreateToolhelp32Snapshot.argtypes = [w.DWORD, w.DWORD]
    k.CloseHandle.argtypes = [w.HANDLE]
    k.OpenProcess.restype = w.HANDLE
    k.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
    k.IsWow64Process.argtypes = [w.HANDLE, ctypes.POINTER(w.BOOL)]
    for f, tipo in (("Process32FirstW", Proceso), ("Process32NextW", Proceso),
                    ("Module32FirstW", Modulo), ("Module32NextW", Modulo)):
        getattr(k, f).argtypes = [w.HANDLE, ctypes.POINTER(tipo)]

    def recorrer(que, pid, tipo, primero, siguiente):
        s = k.CreateToolhelp32Snapshot(que, pid)
        if s in (None, ctypes.c_void_p(-1).value):
            return  # sin permiso sobre ese proceso
        try:
            x = tipo(dwSize=ctypes.sizeof(tipo))
            hay = primero(s, ctypes.byref(x))
            while hay:
                yield x
                hay = siguiente(s, ctypes.byref(x))
        finally:
            k.CloseHandle(s)

    def bits(pid):
        h = k.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return "?"
        try:
            wow = w.BOOL()
            return ("32" if wow.value else "64") if k.IsWow64Process(h, ctypes.byref(wow)) else "?"
        finally:
            k.CloseHandle(h)

    procesos = [(p.pid, p.nombre) for p in recorrer(
        0x2, 0, Proceso, k.Process32FirstW, k.Process32NextW) if p.pid]
    return [(pid, nombre, bits(pid)) for pid, nombre in procesos
            if any(m.nombre.lower() == "odbc32.dll" for m in recorrer(
                0x18, pid, Modulo, k.Module32FirstW, k.Module32NextW))]


def elegir():
    lista = aplicaciones()
    if not lista:
        sys.exit("Ninguna aplicación accesible está usando ODBC ahora. Abre la tuya, conéctala y repite.\n"
                 "Si ya está abierta, puede que haga falta ejecutar esto como administrador.")
    print(f"{'PID':>7}  Bits  Aplicación")
    for pid, nombre, b in lista:
        print(f"{pid:>7}  {b:<4}  {nombre}")
    print("\nEs una prueba: engancharse puede cerrar la aplicación elegida. Guarda antes lo que tengas a medias en ella.")
    respuesta = input("\nPID que quieres seguir: ").strip()
    if respuesta not in {str(x[0]) for x in lista}:
        sys.exit("Ese PID no está en la lista.")
    return int(respuesta)


def seguir(pid, modulo="odbc32.dll"):
    try:
        sesion = frida.attach(pid)
    except frida.PermissionDeniedError:
        sys.exit("Windows no deja engancharse a esa aplicación: prueba como administrador.")
    except frida.ProcessNotFoundError:
        sys.exit("Esa aplicación ya no está abierta.")
    cerrada = []
    sesion.on("detached", lambda motivo, *_: cerrada.append(motivo))

    def mensaje(m, _datos):
        if m["type"] == "error":
            print("ERROR DEL ENGANCHE:", m.get("description"), flush=True)
        elif "listo" in m["payload"]:
            print(f"Enganchado ({m['payload']['arch']}, {m['payload']['listo']} funciones). Ctrl+C para parar.\n"
                  f"{'Hora':<8}  {'Función':<14} {'Resultado':<10} {'Filas':>6}  {'Tiempo(s)':>8}  Información", flush=True)
        else:
            print(linea(m["payload"]), flush=True)

    guion = sesion.create_script(AGENTE.replace("MODULO", repr(modulo)))
    guion.on("message", mensaje)
    guion.load()
    try:
        while not cerrada:
            time.sleep(0.2)
        print("La aplicación se ha cerrado.")
    except KeyboardInterrupt:
        guion.unload()
        sesion.detach()
        print("Seguimiento parado; la aplicación sigue abierta.")


if __name__ == "__main__":
    if len(sys.argv) > 1 and not sys.argv[1].isdigit():
        sys.exit(__doc__)
    seguir(int(sys.argv[1]) if len(sys.argv) > 1 else elegir(), *sys.argv[2:3])
