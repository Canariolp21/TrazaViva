# Aplicacion inventada que hace consultas por ODBC sobre clientes.csv, para probar sin riesgo.
param([int]$Vueltas = 100)
$bits = 8 * [IntPtr]::Size
Write-Host "Aplicacion de ejemplo, $bits bits, PID $PID"
$c = New-Object System.Data.Odbc.OdbcConnection "Driver={Microsoft Text Driver (*.txt; *.csv)};Dbq=$PSScriptRoot;PWD=inventada"
for ($i = 1; $i -le $Vueltas; $i++) {
  foreach ($sql in 'SELECT * FROM clientes.csv', 'SELECT nombre FROM clientes.csv WHERE id > 1', 'SELECT * FROM no_existe.csv') {
    try {
      if ($c.State -ne 'Open') { $c.Open() }
      $k = $c.CreateCommand(); $k.CommandText = $sql
      $r = $k.ExecuteReader(); $n = 0; while ($r.Read()) { $n++ }; $r.Close()
      Write-Host "$i  $n filas  $sql"
    } catch { Write-Host "$i  error   $sql" }
  }
  Start-Sleep -Seconds 1
}
$c.Close()
