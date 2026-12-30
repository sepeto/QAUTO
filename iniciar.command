#!/bin/sh
# macOS: doble clic. Linux: ./iniciar.command
# Prepara QAuto la primera vez y abre el panel.
cd "$(dirname "$0")" || exit 1
if ! command -v python3 >/dev/null 2>&1; then
  echo "QAuto necesita Python 3.10 o superior: https://www.python.org/downloads/"
  exit 1
fi
exec python3 runtime/iniciar.py "$@"
