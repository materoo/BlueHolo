#!/usr/bin/env bash
set -euo pipefail

raiz="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)"
dados="${XDG_DATA_HOME:-$HOME/.local/share}"
config="${XDG_CONFIG_HOME:-$HOME/.config}"
cache="${XDG_CACHE_HOME:-$HOME/.cache}"
icones="$dados/icons/hicolor"
area="$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")"

if [ -x "$raiz/.venv/bin/python" ]; then
    "$raiz/blueholo.sh" --sair || true
fi

rm -f \
    "$dados/applications/blueholo.desktop" \
    "$area/blueholo.desktop" \
    "$config/autostart/blueholo.desktop" \
    "$icones/scalable/apps/blueholo.svg"
if [ -e "$icones/icon-theme.cache" ] && command -v gtk-update-icon-cache >/dev/null; then
    gtk-update-icon-cache -q -t "$icones" || true
fi
rm -rf "$raiz/.venv" "$raiz/.bibliotecas" "$cache/blueholo"
echo "Atalhos, ícone, ambiente Python e biblioteca removidos."

if [ -d "$config/blueholo" ] || [ -d "$dados/blueholo-dados" ]; then
    resposta=""
    read -r -p "Apagar também suas configurações e modelos próprios? [s/N] " resposta || true
    case "$resposta" in
        [sS] | [sS][iI][mM])
            rm -rf "$config/blueholo" "$dados/blueholo-dados"
            echo "Configurações e modelos apagados."
            ;;
        *)
            echo "Configurações e modelos mantidos."
            ;;
    esac
fi

echo "O código continua em: $raiz"
