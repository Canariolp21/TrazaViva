// Se carga dentro de la aplicación seguida: engancha las funciones de odbc32.dll al código de agente.c y manda lo que anota.
const odbc = Process.getModuleByName(MODULO);
const CADA = 50; // ms entre envíos
// Mismo orden que el enum de agente.c y que FUNCIONES en llamadas.py
const FUNCIONES = ['DriverConnect', 'BrowseConnect', 'Connect', 'Disconnect', 'Prepare', 'ExecDirect', 'Execute', 'Tables', 'Columns',
  'PrimaryKeys', 'Statistics', 'Procedures', 'EndTran', 'Transact', 'Cancel', 'Fetch', 'FetchScroll', 'ExtendedFetch', 'ParamData',
  'RowCount', 'DescribeCol', 'ColAttribute', 'ColAttributes', 'BindCol', 'BindParameter', 'GetData', 'SetStmtAttr', 'MoreResults',
  'CloseCursor', 'FreeStmt', 'AllocHandle', 'AllocStmt', 'FreeHandle'];

const diagnostico = Memory.alloc(Process.pointerSize);
diagnostico.writePointer(odbc.findExportByName('SQLGetDiagRecW') || NULL);
const w32 = Process.platform === 'windows' && Process.arch === 'ia32';
const c = new CModule((w32 ? '#define WINDOWS_32\n' : '') + CODIGO_C, { diagnostico });
const tomar = new NativeFunction(c.tomar, 'pointer', ['pointer', 'pointer']);
const largo = Memory.alloc(4), perdidas = Memory.alloc(4);

let libre = true; // TrazaViva ya ha tratado el envío anterior

function mandar() {
  const datos = tomar(largo, perdidas), n = largo.readS32(), p = perdidas.readS32();
  if (!n && !p) return;
  libre = false;
  recv('sigue', () => { libre = true; });
  send({ perdidas: p }, datos.readByteArray(n));
}

const vistas = new Set();
FUNCIONES.forEach((nombre, i) => {
  for (const sufijo of ['W', 'A', '']) {
    const p = odbc.findExportByName('SQL' + nombre + sufijo);
    if (!p || vistas.has(p.toString())) continue;
    vistas.add(p.toString());
    Interceptor.attach(p, { onEnter: c.onEnter, onLeave: c.onLeave }, ptr(i * 2 + (sufijo === 'W' ? 1 : 0)));
  }
});
setInterval(() => { if (libre) mandar(); }, CADA);
rpc.exports = { dispose: mandar };
send({ listo: vistas.size, ansi: Process.platform === 'windows' ? 'mbcs' : 'utf-8', puntero: Process.pointerSize });
