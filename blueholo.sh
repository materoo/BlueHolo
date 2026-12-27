#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")"

if [ ! -x .venv/bin/python ]; then
    echo "O BlueHolo ainda não foi instalado. Rode ./install.sh" >&2
    exit 1
fi

exec .venv/bin/python -m blueholo "$@"
