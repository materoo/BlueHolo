#!/usr/bin/env bash
set -euo pipefail

raiz="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
destino="$raiz/.bibliotecas"

if /sbin/ldconfig -p | grep 'libxcb-cursor.so.0' >/dev/null; then
    echo "libxcb-cursor já está no sistema"
    exit 0
fi

if [ -e "$destino/libxcb-cursor.so.0" ]; then
    echo "libxcb-cursor já está na pasta do app"
    exit 0
fi

temporaria="$(mktemp -d)"
trap 'rm -rf "$temporaria"' EXIT
cd "$temporaria"
apt-get download libxcb-cursor0
dpkg-deb -x libxcb-cursor0_*.deb extraido
mkdir -p "$destino"
cp -L extraido/usr/lib/*/libxcb-cursor.so.0 "$destino/"
echo "libxcb-cursor instalada em $destino"
