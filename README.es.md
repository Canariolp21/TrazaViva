<p align="center">
  <a href="README.md">English</a> · <b>Español</b> · <a href="README.pt.md">Português</a>
</p>

<p align="center">
  <img src="docs/img/banner.png" alt="TrazaViva: lector de ficheros en tiempo real para Windows y Linux" width="100%">
</p>

<p align="center">
  <img alt="Windows de 64 bits" src="https://img.shields.io/badge/Windows-64%20bits-005FB8">
  <img alt="Linux de 64 bits" src="https://img.shields.io/badge/Linux-64%20bits-005FB8">
  <img alt="Python 3.10 a 3.14" src="https://img.shields.io/badge/Python-3.10%20a%203.14-3776AB?logo=python&logoColor=white">
  <img alt="Licencia MIT" src="https://img.shields.io/badge/licencia-MIT-17714B">
  <img alt="100 % local" src="https://img.shields.io/badge/datos-100%25%20local-555">
</p>

<p align="center">
  <b>Mira cómo crecen tus logs en tiempo real, cada uno en su pestaña, y encuentra lo que buscas al momento.</b><br>
  En Windows, también enseña en vivo lo que hace una aplicación por ODBC.
</p>

<p align="center">
  <a href="../../releases/latest"><b>⬇️ Descargar TrazaViva para Windows o Linux</b></a>
  &nbsp;·&nbsp; <a href="Manual_TrazaViva.pdf"><b>📘 Manual de usuario (PDF)</b></a>
  &nbsp;·&nbsp; <a href="#cómo-se-usa">Cómo se usa</a>
  &nbsp;·&nbsp; <a href="#seguimiento-de-odbc">Seguimiento de ODBC</a>
  &nbsp;·&nbsp; <a href="#preguntas-frecuentes">Preguntas frecuentes</a>
  &nbsp;·&nbsp; <a href="CHANGELOG.md#cambios">Cambios</a>
</p>

> [!WARNING]
> **En Windows, el seguimiento de ODBC puede hacer saltar el antivirus.** Usa [Frida](https://frida.re), que algunos antivirus marcan como sospechosa. Lee [Seguimiento de ODBC](#seguimiento-de-odbc) antes de usarlo, sobre todo en un equipo corporativo.

---

## Índice

- [¿Qué es TrazaViva?](#qué-es-trazaviva)
- [Capturas](#capturas)
- [Qué puede hacer](#qué-puede-hacer)
- [Cómo se usa](#cómo-se-usa)
- [Seguimiento de ODBC](#seguimiento-de-odbc)
- [Privacidad](#privacidad)
- [Limitaciones](#limitaciones)
- [Preguntas frecuentes](#preguntas-frecuentes)
- [Para desarrolladores](#para-desarrolladores)
- [Créditos y componentes de terceros](#créditos-y-componentes-de-terceros)
- [Licencia](#licencia)

## ¿Qué es TrazaViva?

Un programa de escritorio para ver ficheros de texto que otro programa está escribiendo, como los logs. Abres los que quieras, cada uno en su pestaña, y las líneas nuevas aparecen solas. Puedes buscar dentro, resaltar con colores lo que te interesa y pausar cuando quieras leer con calma.

## Capturas

<p align="center">
  <img src="docs/img/01_principal.png" alt="Un log abierto con una búsqueda y tres reglas de color" width="85%">
  <br><sub>Un log en vivo, con una búsqueda en amarillo y tres reglas de color.</sub>
</p>

<p align="center">
  <img src="docs/img/08_filtro.png" alt="Panel de filtro debajo de la traza" width="85%">
  <br><sub><b>Filtro:</b> arriba, la traza completa; abajo, solo las líneas que buscas.</sub>
</p>

<table>
  <tr>
    <td width="50%"><img src="docs/img/02_odbc.png" alt="Seguimiento de ODBC"><br><sub><b>ODBC en vivo:</b> cada consulta con su tiempo, sus parámetros y sus filas. Marca las lentas y las repetidas.</sub></td>
    <td width="50%"><img src="docs/img/05_oscuro.png" alt="Tema oscuro"><br><sub><b>Tema oscuro:</b> se cambia con un clic.</sub></td>
  </tr>
  <tr>
    <td><img src="docs/img/03_reglas.png" alt="Ventana de reglas de color"><br><sub><b>Reglas de color:</b> cada texto con su color, solo la palabra o toda la línea.</sub></td>
    <td><img src="docs/img/04_odbc_lista.png" alt="Lista de aplicaciones que usan ODBC"><br><sub><b>Elegir aplicación:</b> las que usan ODBC en ese momento, de 32 y de 64 bits.</sub></td>
  </tr>
</table>

<p align="center">
  <img src="docs/img/07_linux.png" alt="TrazaViva en Linux, sin el botón ODBC" width="85%">
  <br><sub><b>En Linux:</b> la misma ventana, sin la parte de ODBC.</sub>
</p>

<sub>Los datos de las capturas son inventados.</sub>

## Qué puede hacer

- **Varios ficheros en pestañas.** Si llegan líneas a una pestaña que no estás mirando, te dice cuántas.
- **Refresco a tu gusto** en cada fichero: automático o entre 0,25 y 5 segundos. Y un botón para pausar y continuar.
- **Aguanta los cambios de fichero.** Si el log se vacía o empieza de nuevo con el mismo nombre, sigue leyendo, sin bloquear al programa que lo escribe.
- **Búsqueda** con texto normal o expresiones regulares, sin distinguir mayúsculas. Trae una [ayuda con ejemplos](docs/img/06_expresiones.png) de fechas, correos, códigos HTTP, tramas de red, SQL y mucho más, que se aplican con un clic. El [manual](Manual_TrazaViva.pdf) las explica todas.
- **Panel de filtro** debajo de la traza, solo con las líneas que cumplen la búsqueda y en vivo.
- **Reglas de color** que se recuerdan y valen para todas las pestañas, con el recuento de cada una.
- **ODBC en vivo (solo en Windows):** conexiones, consultas, parámetros, filas, tiempos y errores.
- **Ficheros de cualquier tamaño.** Los muy grandes se abren enseguida por el final, y lo anterior se carga al subir, con sus números de línea reales.
- **Ligero.** Guarda las líneas comprimidas en memoria.
- **Español, inglés y portugués**, con tema claro y oscuro.

## Cómo se usa

> 📘 ¿Prefieres una guía completa con capturas? Está todo en el [**manual de usuario (PDF)**](Manual_TrazaViva.pdf).

### Windows: el programa ya hecho (recomendado)

1. Descarga `TrazaViva.exe` desde [Releases](../../releases/latest).
2. Haz doble clic. No hace falta instalar nada más.
3. Arrastra tus ficheros a la ventana o pulsa **Abrir**.

> Windows puede avisar con «Windows protegió su PC» porque el programa no está firmado. Pulsa **Más información → Ejecutar de todas formas**.

### Linux: el programa ya hecho (recomendado)

1. Descarga `TrazaViva-1.7-x86_64.AppImage` desde [Releases](../../releases/latest).
2. Dale permiso de ejecución y ábrelo:
   ```sh
   chmod +x TrazaViva-1.7-x86_64.AppImage
   ./TrazaViva-1.7-x86_64.AppImage
   ```

Es un solo fichero y no hay que instalarlo. También puedes darle el permiso en **Propiedades → Permisos** y abrirlo con doble clic. Si dice que falta FUSE, instala el paquete `fuse3` o ábrelo con `--appimage-extract-and-run`.

**Para tenerlo en el menú de aplicaciones**, descarga en su lugar `TrazaViva-1.7-linux-x86_64.tar.gz` e instálalo en tu usuario, sin `sudo`:

```sh
tar xzf TrazaViva-1.7-linux-x86_64.tar.gz
cd TrazaViva-1.7-linux-x86_64
./instalar.sh
```

Para quitarlo: `./instalar.sh --quitar`. La versión de Linux sirve para seguir ficheros; no incluye ODBC ni Frida.

### Desde el código (con Python)

1. Instala [Python](https://www.python.org/downloads/) de 64 bits, de 3.10 a 3.14 (la variante 3.14t no sirve).
2. Descarga el proyecto (botón verde **Code → Download ZIP**) y descomprímelo.
3. En Windows, doble clic en **`generar_exe.bat`**. Prepara todo y deja el programa en `dist\TrazaViva.exe`.
4. En Linux, ejecuta **`sh generar_linux.sh`**. Deja el programa, su `.tar.gz` y su `.AppImage` en `dist/`.
5. Después, **`ejecutar.bat`** o **`sh ejecutar.sh`** abre TrazaViva directamente desde el código.

### Atajos de teclado

| Atajo | Qué hace |
|---|---|
| `Ctrl+O` | Abrir ficheros |
| `Ctrl+F` | Ir al buscador |
| `Intro` / `Mayús+Intro` (en el buscador) o `F3` / `Mayús+F3` | Coincidencia siguiente / anterior |
| `Ctrl+Tab` / `Ctrl+Mayús+Tab` | Pestaña siguiente / anterior |
| `Ctrl+W` | Cerrar la pestaña |
| `Ctrl+S` | Guardar en un fichero lo que muestra una pestaña ODBC (solo en Windows) |
| `Ctrl+Mayús+W` | Abrir **Diagnóstico**, el registro de errores de la propia aplicación (solo con el teclado, no hay botón) |

## Seguimiento de ODBC

*Solo en la versión de Windows.*

Pulsa **ODBC**, elige una aplicación (o todas) y verás en una pestaña lo que hace desde ese momento. Con un clic en una línea sale el SQL completo, sus parámetros, las primeras 100 filas o el error.

**Antes de usarlo, ten en cuenta que:**

- **Puede saltar el antivirus.** Para ver las llamadas, TrazaViva se engancha a la otra aplicación con [Frida](https://frida.re), una herramienta de análisis de software. En un equipo corporativo, pide permiso antes a tu departamento de informática.
- **Podría cerrar la aplicación seguida.** No la modifica en el disco, pero guarda antes lo que tengas a medias.
- **Si se abrió como administrador**, TrazaViva también tiene que abrirse así.
- **Las consultas pueden llevar datos personales.** Úsalo solo con aplicaciones que tengas permiso para analizar y revisa lo que guardes antes de compartirlo.

Para probarlo sin riesgo, `ejemplo_odbc.bat` abre una aplicación inventada de 32 bits que hace consultas a un fichero de ejemplo.

Si solo quieres leer ficheros, no pulses **ODBC**: TrazaViva no se engancha a nada hasta que eliges una aplicación.

## Privacidad

- Todo ocurre **en tu PC**. TrazaViva no tiene servidores ni envía datos a ningún sitio.
- Solo lee tus ficheros; nunca escribe en ellos.
- Las contraseñas de las cadenas de conexión ODBC se ocultan.
- Recuerda tus preferencias y reglas de color en `%APPDATA%\TrazaViva\ajustes.json` (en Linux, `~/.config/TrazaViva/ajustes.json`).
- El registro de diagnóstico está apagado hasta que lo activas. No guarda el contenido de tus ficheros ni lo que buscas, pero sí nombres de carpetas y archivos.

## Limitaciones

- Para **Windows de 64 bits** (probado en Windows 11) y **Linux x86_64** con escritorio y glibc 2.34 o posterior (probado en Ubuntu 22.04 y 24.04).
- El seguimiento de ODBC solo existe en Windows.
- Abre ficheros de cualquier tamaño. Hasta 500 MB se abren enteros; los mayores, por el final, y lo anterior se carga solo al subir. La búsqueda mira lo que está cargado: un aviso lo dice, y **Buscar también en lo anterior** la extiende a todo el fichero, lo que ocupa más memoria. Tu fichero no se modifica.
- Lee texto en UTF-8, UTF-16 (con su marca inicial) y Windows-1252.
- En ODBC solo se ve lo que ocurre desde que te conectas, no lo anterior.

## Preguntas frecuentes

<details>
<summary><b>Mi antivirus avisa al abrirlo o al usar ODBC</b></summary>

El programa no está firmado y lleva dentro Frida, que algunos antivirus marcan porque también puede usarse con malas intenciones. El código está aquí para que cualquiera lo revise, y con `generar_exe.bat` puedes crear tu propio `.exe`. En un equipo corporativo, no lo desbloquees por tu cuenta: consulta a informática.
</details>

<details>
<summary><b>Mi aplicación no sale en la lista de ODBC</b></summary>

Tiene que estar abierta y haber usado ya ODBC. Pulsa «Actualizar lista». Si sigue sin salir, cierra TrazaViva y ábrelo como administrador.
</details>

<details>
<summary><b>TrazaViva falla o se comporta de forma extraña</b></summary>

Pulsa `Ctrl+Mayús+W` con la ventana de TrazaViva delante: se abre **Diagnóstico**. No tiene botón, así que es la única forma de entrar. Activa el interruptor, repite lo que provoca el problema y consulta el log en esa misma ventana. Desactívalo al terminar.
</details>

<details>
<summary><b>En Linux, un log de <code>/var/log</code> dice «Permission denied»</b></summary>

Tu usuario no puede leerlo. En Ubuntu y Debian suele bastar con `sudo usermod -aG adm $USER` y volver a iniciar sesión. No abras TrazaViva como root.
</details>

<details>
<summary><b>El log dejó de estar disponible</b></summary>

TrazaViva lo sigue intentando y continúa solo en cuanto el fichero vuelve a aparecer con el mismo nombre.
</details>

<details>
<summary><b>Busco un texto con símbolos y no lo encuentra</b></summary>

Las expresiones regulares están activadas al empezar, y en ellas símbolos como `.`, `(` o `?` tienen un significado especial. Desactiva el botón **`.*`** para buscar el texto tal cual.
</details>

## Para desarrolladores

Hecho en **Python + PySide6**. El seguimiento de ODBC usa **Frida**, con un agente en C.

| Fichero | Para qué sirve |
|---|---|
| `generar_exe.bat` | Prepara el entorno si falta y crea `dist\TrazaViva.exe`. Con `carpeta` crea una carpeta en vez de un solo archivo |
| `generar_linux.sh` | Lo mismo en Linux: crea `dist/TrazaViva`, su `.tar.gz` y su `.AppImage` |
| `ejecutar.bat`, `ejecutar.sh` | Abren TrazaViva sin crear el ejecutable |
| `ejemplo_odbc.bat` | Abre la aplicación de ejemplo que usa ODBC |
| `probar_odbc.bat` | Prueba mínima de ODBC en la consola |

Pruebas: `.venv\Scripts\python -m unittest discover pruebas` (en Linux, `.venv/bin/python`)

**Estructura:**

```
main.py                        arranque
trazaviva/
  ventana.py, vista.py,
  dialogos.py, estilo.py       interfaz
  lector.py, documento.py      lectura en vivo y búsqueda
  odbc.py, llamadas.py         seguimiento de ODBC
  ajustes.py, registro.py,
  textos.py                    preferencias, log propio e idiomas
  ejemplos.py                  ejemplos de la ayuda de expresiones regulares
recursos/
  agente.js, agente.c          lo que se carga en la aplicación seguida
  textos.json                  traducciones
exe.spec, version_exe.txt      receta del ejecutable y propiedades del .exe
imagen_carga.py                dibujo de la ventana de carga (Windows)
instalador_linux/              instalador y LEEME de la versión de Linux
pruebas/                       pruebas automáticas
ejemplo/                       aplicación inventada para probar ODBC
README.es.md                   este fichero (español)
README.md, README.pt.md        lo mismo en inglés y en portugués
Manual_TrazaViva.pdf           manual de usuario en español
Manual_TrazaViva_EN.pdf        manual en inglés
Manual_TrazaViva_PT.pdf        manual en portugués
CHANGELOG.md                   cambios de cada versión
licenses/                      textos de licencia de terceros
docs/img/                      imágenes de los README
```

No subas logs ni consultas reales. `.gitignore` ya excluye `log/`, `capturas/`, los `.log` y los `odbc-*.txt`.

## Créditos y componentes de terceros

TrazaViva se apoya en estos proyectos libres. ¡Gracias a sus autores!

| Componente | Para qué | Licencia |
|---|---|---|
| [Python](https://www.python.org/) | lenguaje | PSF |
| [PySide6 / Qt](https://doc.qt.io/qtforpython-6/) | interfaz | LGPL-3.0 |
| [Frida](https://frida.re) | seguimiento de ODBC (solo Windows) | wxWindows 3.1 |
| [PyInstaller](https://pyinstaller.org/) | crear los ejecutables | GPL-2.0 con excepción |
| [Tcl/Tk](https://www.tcl-lang.org/) | ventana de carga del `.exe` de Windows | Tcl/Tk |

Detalles de cada licencia en [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) (en inglés).

## Licencia

El código de TrazaViva se publica con licencia **MIT** (ver [LICENSE](LICENSE)): puedes usarlo, copiarlo y modificarlo libremente, citando al autor.
Los componentes de terceros mantienen sus propias licencias.
