# Componentes de terceros

El código de TrazaViva es MIT (ver [LICENSE](LICENSE)). Este archivo recoge los componentes de otros autores que usa, su licencia y dónde está su código fuente.

En este repositorio no hay programas ni bibliotecas de terceros: se instalan con pip. Los textos de sus licencias están en [`licenses/`](licenses).

## 1. Dependencias de Python

| Paquete | Uso | Licencia | Código |
|---|---|---|---|
| PySide6 6.12.1 y Shiboken6 (Qt for Python) | interfaz | LGPL-3.0 ([texto](licenses/LGPL-3.0.txt), que complementa a la [GPL-3.0](licenses/GPL-3.0.txt)) | <https://code.qt.io/cgit/pyside/pyside-setup.git/> |
| Qt 6 (dentro de PySide6) | interfaz | LGPL-3.0 | <https://code.qt.io/cgit/qt/> · <https://download.qt.io/official_releases/qt/> |
| Frida 17.32.2 | seguimiento de ODBC | wxWindows Library Licence 3.1 ([texto](licenses/Frida-wxWindows-3.1.txt), basada en la [LGPL-2.0](licenses/LGPL-2.0.txt)) | <https://github.com/frida/frida> |
| PyInstaller 6.22.3 (solo para crear el `.exe`) | empaquetar | GPL-2.0 con excepción del bootloader | <https://github.com/pyinstaller/pyinstaller> |
| Python | lenguaje | PSF | <https://www.python.org/> |

## 2. Incluidos solo en el `.exe` de Releases

El `.exe` hecho con PyInstaller lleva dentro Python, PySide6 con las partes de Qt que hacen falta, y Frida.

**Qt y PySide6 (LGPL-3.0):** se usan sin modificar. Puedes sustituirlos por otra versión compatible: cambia el número en `requirements.txt` y ejecuta `generar_exe.bat`, que vuelve a crear el programa desde este código.

**Frida:** se usa sin modificar. Lleva dentro, a su vez, otras bibliotecas libres, entre ellas GLib y TinyCC (LGPL-2.1, [texto](licenses/LGPL-2.1.txt)), QuickJS (MIT) y Capstone (BSD). Su código está en <https://github.com/frida>.

## 3. Recursos gráficos

- Icono y logo de TrazaViva (`recursos/trazaviva.*`, `docs/img/logo.png`): propios del proyecto, MIT.
- Fuentes que se ven en las imágenes de `docs/img/`: Inter (SIL Open Font License 1.1, <https://rsms.me/inter/>) y DejaVu Sans Mono (<https://dejavu-fonts.github.io/>). La aplicación no las incluye.

## Marcas

Windows, SQL Server y Access son marcas de Microsoft. Oracle, MySQL, PostgreSQL y Qt son marcas de sus respectivos dueños. TrazaViva es un proyecto independiente, no afiliado a ninguno de ellos ni a Frida.
