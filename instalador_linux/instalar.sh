#!/bin/sh
# Instala TrazaViva para el usuario actual, sin permisos de administrador.
#   ./instalar.sh           instala o actualiza
#   ./instalar.sh --quitar  desinstala (conserva las preferencias)
set -e
DATOS="${XDG_DATA_HOME:-$HOME/.local/share}"
BIN="$HOME/.local/bin"
LANZADOR="$DATOS/applications/trazaviva.desktop"
ICONO="$DATOS/icons/hicolor/scalable/apps/trazaviva.svg"

actualizar_menu() {
    if command -v update-desktop-database >/dev/null 2>&1; then
        update-desktop-database "$DATOS/applications" 2>/dev/null || true
    fi
}

if [ "$1" = "--quitar" ]; then
    rm -f "$BIN/trazaviva" "$LANZADOR" "$ICONO"
    actualizar_menu
    echo "TrazaViva desinstalado."
    exit 0
fi

cd "$(dirname "$0")"
mkdir -p "$BIN" "$(dirname "$LANZADOR")" "$(dirname "$ICONO")"
install -m 755 TrazaViva "$BIN/trazaviva"
install -m 644 trazaviva.svg "$ICONO"
cat > "$LANZADOR" <<FIN
[Desktop Entry]
Type=Application
Name=TrazaViva
Comment=Real-time file reader
Comment[es]=Lector de ficheros en tiempo real
Comment[pt]=Leitor de ficheiros em tempo real
Exec="$BIN/trazaviva" %F
Icon=trazaviva
Terminal=false
Categories=Utility;Development;
MimeType=text/plain;text/x-log;
StartupWMClass=trazaviva
FIN
actualizar_menu
echo "Listo: busca TrazaViva en el menú de aplicaciones."
