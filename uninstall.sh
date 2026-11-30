#!/bin/sh
# Remove o LogiDock instalado por install.sh. Nao apaga ~/.config/logidock nem
# arquivos que nao tenham sido criados pelo LogiDock.
set -eu

APP_ID=io.github.kassiobraga.LogiDock
MARCA_LANCADOR="# logidock-launcher: $APP_ID"
MARCA_DESKTOP="# logidock-install-marker: $APP_ID"

DADOS=${XDG_DATA_HOME:-$HOME/.local/share}
LANCADOR=$HOME/.local/bin/logidock
DESKTOP=$DADOS/applications/$APP_ID.desktop
ICONES=$DADOS/icons/hicolor

for c in "$HOME" "$DADOS"; do
    case $c in
        *[!A-Za-z0-9_./+@,:=%-]*)
            echo "Erro: o caminho '$c' tem espacos ou caracteres especiais, que o desinstalador nao trata." >&2
            exit 1 ;;
    esac
done

if [ -e "$LANCADOR" ] && grep -qxF "$MARCA_LANCADOR" "$LANCADOR" 2>/dev/null; then
    rm -f "$LANCADOR"
elif [ -e "$LANCADOR" ]; then
    echo "aviso: $LANCADOR nao foi criado pelo LogiDock; mantido." >&2
fi
if [ -e "$DESKTOP" ] && grep -qxF "$MARCA_DESKTOP" "$DESKTOP" 2>/dev/null; then
    rm -f "$DESKTOP"
fi

rm -rf "${DADOS:?}/$APP_ID"
rm -rf "${XDG_CACHE_HOME:-$HOME/.cache}/${APP_ID:?}"
rm -f "$ICONES/scalable/apps/$APP_ID.svg"
for t in 48 64 128 256; do
    rm -f "$ICONES/${t}x${t}/apps/$APP_ID.png"
done

command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$DADOS/applications" || true
command -v gtk-update-icon-cache >/dev/null 2>&1 && gtk-update-icon-cache -q -f -t "$ICONES" || true

echo "LogiDock removido. Suas preferencias em ~/.config/logidock foram mantidas."
