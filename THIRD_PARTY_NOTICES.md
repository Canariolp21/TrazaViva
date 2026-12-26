# Third-party components

The TrazaViva code is MIT (see [LICENSE](LICENSE)). This file lists the components by other authors that it uses, their licences and where to find their source code.

This repository contains no third-party programs or libraries: they are installed with pip. Their licence texts are in [`licenses/`](licenses).

## 1. Python dependencies

| Package | Use | Licence | Source code |
|---|---|---|---|
| PySide6 6.12.1 and Shiboken6 (Qt for Python) | interface | LGPL-3.0 ([text](licenses/LGPL-3.0.txt), which supplements the [GPL-3.0](licenses/GPL-3.0.txt)) | <https://code.qt.io/cgit/pyside/pyside-setup.git/> |
| Qt 6 (inside PySide6) | interface | LGPL-3.0 | <https://code.qt.io/cgit/qt/> · <https://download.qt.io/official_releases/qt/> |
| Frida 17.32.2 (Windows only) | ODBC tracking | wxWindows Library Licence 3.1 ([text](licenses/Frida-wxWindows-3.1.txt), based on the [LGPL-2.0](licenses/LGPL-2.0.txt)) | <https://github.com/frida/frida> |
| PyInstaller 6.22.3 (only to build the executables) | packaging | GPL-2.0 with the bootloader exception | <https://github.com/pyinstaller/pyinstaller> |
| Python | language | PSF | <https://www.python.org/> |

## 2. Included only in the executables in Releases

The executables built with PyInstaller contain Python and PySide6 with the parts of Qt they need. The Windows `.exe` also contains Frida; the Linux program does not.

**Qt and PySide6 (LGPL-3.0):** used unmodified. You can replace them with another compatible version: change the number in `requirements.txt` and run `generar_exe.bat` (on Linux, `generar_linux.sh`), which rebuilds the program from this source code.

**Frida (Windows only):** used unmodified. It in turn contains other open-source libraries, including GLib and TinyCC (LGPL-2.1, [text](licenses/LGPL-2.1.txt)), QuickJS (MIT) and Capstone (BSD). Its source code is at <https://github.com/frida>.

**Tcl/Tk (Windows only):** used unmodified, only to show the loading window. Tcl/Tk licence ([text](licenses/Tcl-Tk.txt)), <https://www.tcl-lang.org/>.

**ICU (inside Qt):** Unicode License v3, <https://github.com/unicode-org/icu>.

**X11 and keyboard libraries (Linux only):** some `libxcb-*` and `libxkbcommon*` libraries from Ubuntu 22.04, unmodified, under the MIT/X11 licence: <https://xcb.freedesktop.org/> and <https://xkbcommon.org/>.

**AppImage runtime (only in the `.AppImage`):** [type2-runtime](https://github.com/AppImage/type2-runtime) (MIT), unmodified, which includes libfuse (LGPL-2.1, [text](licenses/LGPL-2.1.txt), <https://github.com/libfuse/libfuse>), squashfuse (BSD), zstd (BSD) and zlib.

## 3. Graphic resources

- TrazaViva icon and logo (`recursos/trazaviva.*`, `docs/img/logo.png`): the project's own, MIT.
- Fonts seen in the images in `docs/img/`: Inter (SIL Open Font License 1.1, <https://rsms.me/inter/>) and DejaVu Sans Mono (<https://dejavu-fonts.github.io/>). The application does not include them.

## Trademarks

Windows, SQL Server and Access are trademarks of Microsoft. Oracle, MySQL, PostgreSQL and Qt are trademarks of their respective owners. TrazaViva is an independent project, not affiliated with any of them or with Frida.
