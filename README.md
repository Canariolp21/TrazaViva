<p align="center">
  <b>English</b> · <a href="README.es.md">Español</a> · <a href="README.pt.md">Português</a>
</p>

<p align="center">
  <img src="docs/img/en/banner.png" alt="TrazaViva: real-time file reader for Windows and Linux" width="100%">
</p>

<p align="center">
  <img alt="64-bit Windows" src="https://img.shields.io/badge/Windows-64--bit-005FB8">
  <img alt="64-bit Linux" src="https://img.shields.io/badge/Linux-64--bit-005FB8">
  <img alt="Python 3.10 to 3.14" src="https://img.shields.io/badge/Python-3.10%20to%203.14-3776AB?logo=python&logoColor=white">
  <img alt="MIT licence" src="https://img.shields.io/badge/licence-MIT-17714B">
  <img alt="100% local" src="https://img.shields.io/badge/data-100%25%20local-555">
</p>

<p align="center">
  <b>Watch your logs grow in real time, each one in its own tab, and find what you are looking for right away.</b><br>
  On Windows, it also shows live what an application does over ODBC.
</p>

<p align="center">
  <a href="../../releases/latest"><b>⬇️ Download TrazaViva for Windows or Linux</b></a>
  &nbsp;·&nbsp; <a href="Manual_TrazaViva_EN.pdf"><b>📘 User manual (PDF)</b></a>
  &nbsp;·&nbsp; <a href="#how-to-use-it">How to use it</a>
  &nbsp;·&nbsp; <a href="#following-odbc">Following ODBC</a>
  &nbsp;·&nbsp; <a href="#frequently-asked-questions">FAQ</a>
  &nbsp;·&nbsp; <a href="CHANGELOG.md">Changelog</a>
</p>

> [!WARNING]
> **On Windows, following ODBC may trigger your antivirus.** It uses [Frida](https://frida.re), which some antivirus products flag as suspicious. Read [Following ODBC](#following-odbc) before using it, especially on a corporate computer.

---

## Contents

- [What is TrazaViva?](#what-is-trazaviva)
- [Screenshots](#screenshots)
- [What it can do](#what-it-can-do)
- [How to use it](#how-to-use-it)
- [Following ODBC](#following-odbc)
- [Privacy](#privacy)
- [Limitations](#limitations)
- [Frequently asked questions](#frequently-asked-questions)
- [For developers](#for-developers)
- [Credits and third-party components](#credits-and-third-party-components)
- [Licence](#licence)

## What is TrazaViva?

A desktop program for viewing text files that another program is writing to, such as logs. You open the ones you want, each in its own tab, and new lines appear by themselves. You can search inside them, highlight what matters to you in colour, and pause whenever you want to read calmly.

## Screenshots

<p align="center">
  <img src="docs/img/en/01_principal.png" alt="An open log with a search and three colour rules" width="85%">
  <br><sub>A live log, with a search in yellow and three colour rules.</sub>
</p>

<p align="center">
  <img src="docs/img/en/08_filtro.png" alt="Filter panel below the log" width="85%">
  <br><sub><b>Filter:</b> the whole log above; below, only the lines you are looking for.</sub>
</p>

<table>
  <tr>
    <td width="50%"><img src="docs/img/en/02_odbc.png" alt="Following ODBC"><br><sub><b>Live ODBC:</b> each query with its time, parameters and rows. Slow and repeated ones are marked.</sub></td>
    <td width="50%"><img src="docs/img/en/05_oscuro.png" alt="Dark theme"><br><sub><b>Dark theme:</b> switch with one click.</sub></td>
  </tr>
  <tr>
    <td><img src="docs/img/en/03_reglas.png" alt="Colour rules window"><br><sub><b>Colour rules:</b> each text in its own colour, just the word or the whole line.</sub></td>
    <td><img src="docs/img/en/04_odbc_lista.png" alt="List of applications using ODBC"><br><sub><b>Choose an application:</b> the ones using ODBC at that moment, both 32-bit and 64-bit.</sub></td>
  </tr>
</table>

<p align="center">
  <img src="docs/img/en/07_linux.png" alt="TrazaViva on Linux, without the ODBC button" width="85%">
  <br><sub><b>On Linux:</b> the same window, without the ODBC part.</sub>
</p>

<sub>All the data in the screenshots is made up.</sub>

## What it can do

- **Several files in tabs.** If lines arrive in a tab you are not looking at, it tells you how many.
- **Refresh at your own pace** for each file: automatic, or every 0.25 to 5 seconds. And a button to pause and resume.
- **Copes with file changes.** If the log is emptied or starts again under the same name, it keeps reading, without locking out the program that writes it.
- **Search** with plain text or regular expressions, ignoring upper and lower case. It includes [help with examples](docs/img/en/06_expresiones.png) of dates, emails, HTTP codes, network packets, SQL and much more, which you can apply with one click. The [manual](Manual_TrazaViva_EN.pdf) explains them all.
- **Filter panel** below the log, with only the lines that match the search, live.
- **Colour rules** that are remembered and apply to every tab, each with its own count.
- **Live ODBC (Windows only):** connections, queries, parameters, rows, times and errors.
- **Files of any size.** Very large ones open right away at the end, and the earlier part loads as you scroll up, with its real line numbers.
- **Light.** It keeps the lines compressed in memory.
- **English, Spanish and Portuguese**, with light and dark themes.

## How to use it

> 📘 Would you rather have a complete guide with screenshots? It is all in the [**user manual (PDF)**](Manual_TrazaViva_EN.pdf).

### Windows: the ready-made program (recommended)

1. Download `TrazaViva.exe` from [Releases](../../releases/latest).
2. Double-click it. There is nothing else to install.
3. Drag your files onto the window or click **Open**.

> Windows may show “Windows protected your PC” because the program is not digitally signed. Click **More info → Run anyway**.

### Linux: the ready-made program (recommended)

1. Download `TrazaViva-1.7-x86_64.AppImage` from [Releases](../../releases/latest).
2. Allow it to run and open it:
   ```sh
   chmod +x TrazaViva-1.7-x86_64.AppImage
   ./TrazaViva-1.7-x86_64.AppImage
   ```

It is a single file and needs no installation. You can also allow it to run from its **Properties → Permissions** and open it with a double-click. If it says that FUSE is missing, install the `fuse3` package or open it with `--appimage-extract-and-run`.

**To have it in the applications menu**, download `TrazaViva-1.7-linux-x86_64.tar.gz` instead and install it for your user, no `sudo` needed:

```sh
tar xzf TrazaViva-1.7-linux-x86_64.tar.gz
cd TrazaViva-1.7-linux-x86_64
./instalar.sh
```

To remove it: `./instalar.sh --quitar`. The Linux version is for following files; it does not include ODBC or Frida.

### From the source code (with Python)

1. Install 64-bit [Python](https://www.python.org/downloads/), from 3.10 to 3.14 (the 3.14t variant will not work).
2. Download the project (green **Code → Download ZIP** button) and unzip it.
3. On Windows, double-click **`generar_exe.bat`**. It prepares everything and leaves the program in `dist\TrazaViva.exe`.
4. On Linux, run **`sh generar_linux.sh`**. It leaves the program, its `.tar.gz` and its `.AppImage` in `dist/`.
5. After that, **`ejecutar.bat`** or **`sh ejecutar.sh`** opens TrazaViva straight from the source code.

### Keyboard shortcuts

| Shortcut | What it does |
|---|---|
| `Ctrl+O` | Open files |
| `Ctrl+F` | Go to the search box |
| `Enter` / `Shift+Enter` (in the search box) or `F3` / `Shift+F3` | Next / previous match |
| `Ctrl+Tab` / `Ctrl+Shift+Tab` | Next / previous tab |
| `Ctrl+W` | Close the tab |
| `Ctrl+S` | Save what an ODBC tab shows to a file (Windows only) |
| `Ctrl+Shift+W` | Open **Diagnostics**, the application's own error log (keyboard only, there is no button) |

## Following ODBC

*Windows version only.*

Click **ODBC**, choose an application (or all of them) and a tab will show what it does from that moment on. Clicking a line shows the full SQL, its parameters, and the first 100 rows or the error.

**Before using it, bear in mind that:**

- **Your antivirus may raise an alert.** To see the calls, TrazaViva attaches to the other application with [Frida](https://frida.re), a software analysis tool. On a corporate computer, ask your IT department for permission first.
- **It could close the application being followed.** It does not modify it on disk, but save any unfinished work first.
- **If the application was opened as administrator**, TrazaViva has to be opened that way too.
- **Queries may contain personal data.** Use it only with applications you are allowed to analyse, and check what you save before sharing it.

To try it safely, `ejemplo_odbc.bat` opens a made-up 32-bit application that queries a sample file.

If you only want to read files, do not click **ODBC**: TrazaViva does not attach to anything until you choose an application.

## Privacy

- Everything happens **on your PC**. TrazaViva has no servers and does not send data anywhere.
- It only reads your files; it never writes to them.
- Passwords in ODBC connection strings are hidden.
- It remembers your preferences and colour rules in `%APPDATA%\TrazaViva\ajustes.json` (on Linux, `~/.config/TrazaViva/ajustes.json`).
- The diagnostic log is off until you turn it on. It does not store the content of your files or what you search for, but it does store folder and file names.

## Limitations

- For **64-bit Windows** (tested on Windows 11) and **x86_64 Linux** with a desktop and glibc 2.34 or later (tested on Ubuntu 22.04 and 24.04).
- Following ODBC is only available on Windows.
- It opens files of any size. Up to 500 MB they open in full; larger ones open at the end, and the earlier part loads by itself as you scroll up. The search covers what is loaded: a notice says so, and **Search the earlier part too** extends it to the whole file, which uses more memory. Your file is not modified.
- It reads text in UTF-8, UTF-16 (with its byte order mark) and Windows-1252.
- In ODBC you only see what happens after you connect, not what came before.

## Frequently asked questions

<details>
<summary><b>My antivirus warns me when I open it or use ODBC</b></summary>

The program is not digitally signed and includes Frida, which some antivirus products flag because it can also be used with bad intentions. The code is here for anyone to review, and with `generar_exe.bat` you can build your own `.exe`. On a corporate computer, do not unblock it yourself: ask your IT department.
</details>

<details>
<summary><b>My application is not in the ODBC list</b></summary>

It has to be open and must have used ODBC already. Click “Refresh list”. If it still does not appear, close TrazaViva and open it as administrator.
</details>

<details>
<summary><b>TrazaViva fails or behaves strangely</b></summary>

Press `Ctrl+Shift+W` with the TrazaViva window in front: **Diagnostics** opens. It has no button, so this is the only way in. Turn on the switch, repeat what causes the problem and read the log in that same window. Turn it off when you have finished.
</details>

<details>
<summary><b>On Linux, a log in <code>/var/log</code> says “Permission denied”</b></summary>

Your user cannot read it. On Ubuntu and Debian, `sudo usermod -aG adm $USER` and logging in again is usually enough. Do not open TrazaViva as root.
</details>

<details>
<summary><b>The log is no longer available</b></summary>

TrazaViva keeps trying and carries on by itself as soon as the file appears again with the same name.
</details>

<details>
<summary><b>I search for a text with symbols and it is not found</b></summary>

Regular expressions are on by default, and in them symbols such as `.`, `(` or `?` have a special meaning. Turn off the **`.*`** button to search for the exact text.
</details>

## For developers

Made with **Python + PySide6**. ODBC tracking uses **Frida**, with an agent written in C. File names and code comments are in Spanish.

| File | What it is for |
|---|---|
| `generar_exe.bat` | Prepares the environment if needed and creates `dist\TrazaViva.exe`. With the argument `carpeta` it creates a folder instead of a single file |
| `generar_linux.sh` | The same on Linux: creates `dist/TrazaViva`, its `.tar.gz` and its `.AppImage` |
| `ejecutar.bat`, `ejecutar.sh` | Open TrazaViva without creating the executable |
| `ejemplo_odbc.bat` | Opens the sample application that uses ODBC |
| `probar_odbc.bat` | Minimal ODBC test in the console |

Tests: `.venv\Scripts\python -m unittest discover pruebas` (on Linux, `.venv/bin/python`)

**Structure:**

```
main.py                        start-up
trazaviva/
  ventana.py, vista.py,
  dialogos.py, estilo.py       interface
  lector.py, documento.py      live reading and search
  odbc.py, llamadas.py         ODBC tracking
  ajustes.py, registro.py,
  textos.py                    preferences, own log and languages
  ejemplos.py                  examples for the help with regular expressions
recursos/
  agente.js, agente.c          what is loaded into the followed application
  textos.json                  translations
exe.spec, version_exe.txt      recipe of the executable and properties of the .exe
imagen_carga.py                picture of the loading window (Windows)
instalador_linux/              installer and LEEME (readme) of the Linux version
pruebas/                       automated tests
ejemplo/                       made-up application for trying ODBC
README.md                      this file (English)
README.es.md, README.pt.md     the same in Spanish and Portuguese
Manual_TrazaViva_EN.pdf        user manual in English
Manual_TrazaViva.pdf           manual in Spanish
Manual_TrazaViva_PT.pdf        manual in Portuguese
CHANGELOG.md                   changes in each version
licenses/                      third-party licence texts
docs/img/                      images for the README files
```

Do not upload real logs or queries. `.gitignore` already excludes `log/`, `capturas/`, `.log` files and `odbc-*.txt`.

## Credits and third-party components

TrazaViva builds on these open-source projects. Thank you to their authors!

| Component | What for | Licence |
|---|---|---|
| [Python](https://www.python.org/) | language | PSF |
| [PySide6 / Qt](https://doc.qt.io/qtforpython-6/) | interface | LGPL-3.0 |
| [Frida](https://frida.re) | ODBC tracking (Windows only) | wxWindows 3.1 |
| [PyInstaller](https://pyinstaller.org/) | building the executables | GPL-2.0 with exception |
| [Tcl/Tk](https://www.tcl-lang.org/) | loading window of the Windows `.exe` | Tcl/Tk |

Details of each licence in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Licence

The TrazaViva code is published under the **MIT** licence (see [LICENSE](LICENSE)): you can use, copy and modify it freely, crediting the author.
Third-party components keep their own licences.
