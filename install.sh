#!/usr/bin/env bash
set -euo pipefail

if [ "$(id -u)" -eq 0 ]; then
    echo "Rode sem sudo: a instalação é só para o seu usuário." >&2
    exit 1
fi

raiz="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)"
dados="${XDG_DATA_HOME:-$HOME/.local/share}"
icones="$dados/icons/hicolor"
area="$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")"
cd "$raiz"

if [[ "$raiz" == *%* ]]; then
    echo "O caminho da pasta tem o caractere %, que os atalhos não aceitam." >&2
    echo "Renomeie a pasta e rode de novo: $raiz" >&2
    exit 1
fi

uv="$(command -v uv || true)"
if [ -z "$uv" ] && [ -x "$HOME/.local/bin/uv" ]; then
    uv="$HOME/.local/bin/uv"
fi
if [ -z "$uv" ]; then
    echo "Falta o uv, que cria o ambiente Python sem sudo." >&2
    echo "Veja como instalar em https://docs.astral.sh/uv/" >&2
    exit 1
fi

echo "[1/4] Criando o ambiente Python"
"$uv" sync --frozen --no-dev --inexact --python /usr/bin/python3

echo "[2/4] Verificando a biblioteca do Qt"
ferramentas/baixar_xcb.sh

echo "[3/4] Instalando o ícone"
mkdir -p "$icones/scalable/apps"
cp blueholo/recursos/blueholo.svg "$icones/scalable/apps/blueholo.svg"
if [ -e "$icones/icon-theme.cache" ] && command -v gtk-update-icon-cache >/dev/null; then
    gtk-update-icon-cache -q -t "$icones" || true
fi

echo "[4/4] Criando os atalhos"
atalhos=("$dados/applications/blueholo.desktop")
if [ -d "$area" ] && [ "$area" != "$HOME" ] && [ "$area" != "$HOME/" ]; then
    atalhos+=("$area/blueholo.desktop")
fi
.venv/bin/python -m blueholo.aplicacao.atalhos "${atalhos[@]}"
for atalho in "${atalhos[@]:1}"; do
    gio set "$atalho" metadata::trusted true 2>/dev/null || true
done

echo
echo "BlueHolo instalado. Abra pelo menu ou pelo ícone na área de trabalho."
