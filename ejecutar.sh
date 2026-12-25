#!/bin/sh
# Abre TrazaViva sin crear el ejecutable.
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
    echo "Falta el entorno: ejecuta antes: sh generar_linux.sh"
    exit 1
fi
exec .venv/bin/python main.py "$@"
