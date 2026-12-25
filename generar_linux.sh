#!/bin/sh
# Convierte TrazaViva (Python) en un programa de Linux para distribuirlo.
# Deja en dist/ el ejecutable TrazaViva, TrazaViva-<version>-linux-x86_64.tar.gz y TrazaViva-<version>-x86_64.AppImage.
# PYTHON=/ruta/python3 sh generar_linux.sh   usa ese Python (de 3.10 a 3.14).
set -e
cd "$(dirname "$0")"

PY=.venv/bin/python
if [ ! -x "$PY" ]; then
    echo "Creando el entorno virtual..."
    "${PYTHON:-python3}" -m venv .venv
fi
echo "Comprobando dependencias..."
"$PY" -m pip install --disable-pip-version-check -q -r requirements.txt
echo "Generando el ejecutable..."
"$PY" -m PyInstaller --noconfirm --clean exe.spec

VERSION=$("$PY" -c 'import trazaviva; print(trazaviva.VERSION)')
NOMBRE=TrazaViva-$VERSION-linux-$(uname -m)
CARPETA=dist/$NOMBRE
rm -rf "$CARPETA"
mkdir -p "$CARPETA"
cp dist/TrazaViva instalador_linux/LEEME.txt recursos/trazaviva.svg "$CARPETA"
cp instalador_linux/instalar.sh "$CARPETA"
chmod 755 "$CARPETA/TrazaViva" "$CARPETA/instalar.sh"
for x in LICENSE THIRD_PARTY_NOTICES.md licenses; do
    if [ -e "$x" ]; then cp -r "$x" "$CARPETA"; fi
done
tar -C dist --owner=0 --group=0 -czf "dist/$NOMBRE.tar.gz" "$NOMBRE"
rm -rf "$CARPETA"
echo "Listo: $(pwd)/dist/$NOMBRE.tar.gz"

# --- AppImage: un solo fichero que se abre sin instalar nada ---
if [ "$(uname -m)" != x86_64 ]; then exit 0; fi
echo "Generando el AppImage..."
descargar() {  # url, huella SHA-256
    F=build/$(basename "$1")
    if ! echo "$2  $F" | sha256sum -c --status 2>/dev/null; then
        "$PY" -c 'import sys, urllib.request; urllib.request.urlretrieve(*sys.argv[1:])' "$1" "$F"
        echo "$2  $F" | sha256sum -c --quiet
    fi
}
descargar https://github.com/AppImage/appimagetool/releases/download/1.9.1/appimagetool-x86_64.AppImage \
    ed4ce84f0d9caff66f50bcca6ff6f35aae54ce8135408b3fa33abfc3cb384eb0
descargar https://github.com/AppImage/type2-runtime/releases/download/20251108/runtime-x86_64 \
    2fca8b443c92510f1483a883f60061ad09b46b978b2631c807cd873a47ec260d
chmod 755 build/appimagetool-x86_64.AppImage
APPDIR=$(mktemp -d build/AppDir.XXXXXX)
chmod 755 "$APPDIR"
EXE_CARPETA=1 "$PY" -m PyInstaller --noconfirm --distpath "$APPDIR/usr" exe.spec
mkdir -p "$APPDIR/usr/share/applications" "$APPDIR/usr/share/icons/hicolor/scalable/apps" "$APPDIR/usr/share/doc/trazaviva"
mv "$APPDIR/usr/TrazaViva" "$APPDIR/usr/bin"
sed -n '/^\[Desktop Entry\]/,/^StartupWMClass/p' instalador_linux/instalar.sh | sed 's/^Exec=.*/Exec=TrazaViva %F/' > "$APPDIR/trazaviva.desktop"
cp "$APPDIR/trazaviva.desktop" "$APPDIR/usr/share/applications"
cp recursos/trazaviva.svg "$APPDIR"
cp recursos/trazaviva.svg "$APPDIR/usr/share/icons/hicolor/scalable/apps"
ln -s usr/bin/TrazaViva "$APPDIR/AppRun"
for x in LICENSE THIRD_PARTY_NOTICES.md licenses; do
    if [ -e "$x" ]; then cp -r "$x" "$APPDIR/usr/share/doc/trazaviva"; fi
done
APPIMAGE=dist/TrazaViva-$VERSION-x86_64.AppImage
ARCH=x86_64 APPIMAGE_EXTRACT_AND_RUN=1 build/appimagetool-x86_64.AppImage --no-appstream \
    --runtime-file build/runtime-x86_64 "$APPDIR" "$APPIMAGE"
chmod 755 "$APPIMAGE"
echo "Listo: $(pwd)/$APPIMAGE"
