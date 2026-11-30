#!/bin/sh
# Instala o LogiDock so para o usuario atual (~/.local). Nao usa sudo (exceto com --udev) e pode ser repetido.
set -eu

APP_ID=io.github.kassiobraga.LogiDock
MARCA_LANCADOR="# logidock-launcher: $APP_ID"
MARCA_DESKTOP="# logidock-install-marker: $APP_ID"

AQUI=$(cd "$(dirname "$0")" && pwd)
DADOS=${XDG_DATA_HOME:-$HOME/.local/share}
BIN_DIR=$HOME/.local/bin
DESTINO=$DADOS/$APP_ID
LANCADOR=$BIN_DIR/logidock
DESKTOP=$DADOS/applications/$APP_ID.desktop
ICONES=$DADOS/icons/hicolor
UDEV_ORIGEM=$AQUI/data/udev/99-logidock-logitech.rules
UDEV_DESTINO=/etc/udev/rules.d/99-logidock-logitech.rules
INSTALAR_UDEV=0

uso() {
    cat <<'TXT'
Uso: ./install.sh [--udev]

  --udev         instala a regra udev em /etc/udev/rules.d/ (usa sudo) para
                 liberar o controle RGB do teclado Logitech G213 sem root
  -h, --help     mostra esta ajuda
TXT
}

for a in "$@"; do
    case $a in
        --udev) INSTALAR_UDEV=1 ;;
        -h | --help) uso; exit 0 ;;
        *) echo "opcao desconhecida: $a" >&2; uso >&2; exit 2 ;;
    esac
done

# Os caminhos vao para o lancador e o .desktop; aceitamos so caracteres simples.
for c in "$HOME" "$DADOS" "$AQUI"; do
    case $c in
        *[!A-Za-z0-9_./+@,:=%-]*)
            echo "Erro: o caminho '$c' tem espacos ou caracteres especiais, que o instalador nao trata." >&2
            echo "Use um HOME/XDG_DATA_HOME e uma copia do projeto em caminhos sem eles." >&2
            exit 1 ;;
    esac
done

# ---- dependencias
faltam=
if ! command -v python3 >/dev/null 2>&1; then
    faltam="$faltam python3"
else
    set +e
    versao=$(python3 - 2>&1 <<'PY'
import sys
if sys.version_info < (3, 10):
    print("Python 3.10 ou mais novo e necessario (encontrado %d.%d)." % sys.version_info[:2])
    sys.exit(3)
try:
    import gi
    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
    gi.require_version("Rsvg", "2.0")
    from gi.repository import Adw, Gtk, Rsvg
    import cairo
    gi.require_foreign("cairo")
except Exception:
    sys.exit(2)
if Gtk.get_minor_version() < 12:
    print("GTK 4.12 ou mais novo e necessario (encontrado 4.%d)." % Gtk.get_minor_version())
    sys.exit(3)
if Adw.get_minor_version() < 4:
    print("libadwaita 1.4 ou mais nova e necessaria (encontrada 1.%d)." % Adw.get_minor_version())
    sys.exit(3)
PY
    )
    rc=$?
    set -e
    case $rc in
        0) ;;
        3) echo "Erro: $versao" >&2
           echo "Atualize o sistema (ou use uma distribuicao mais nova) e rode o instalador de novo." >&2
           exit 1 ;;
        *) faltam="$faltam python3-gi python3-gi-cairo python3-cairo gir1.2-gtk-4.0 gir1.2-adw-1 gir1.2-rsvg-2.0" ;;
    esac
fi

if [ -n "$faltam" ]; then
    echo "Faltam dependencias (ou instale o LogiDock pelo Flatpak, que ja traz tudo). No Debian/Ubuntu/Mint:" >&2
    echo "  sudo apt install$faltam" >&2
    exit 1
fi

if ! pgrep -x ratbagd >/dev/null 2>&1 && ! systemctl is-active --quiet ratbagd 2>/dev/null; then
    echo "aviso: o servico ratbagd nao parece estar ativo (necessario para o mouse Logitech G102)." >&2
    echo "  No Debian/Ubuntu/Mint: sudo apt install ratbagd && sudo systemctl enable --now ratbagd" >&2
fi

# ---- nao sobrescreve arquivos que nao sao nossos
if [ -e "$LANCADOR" ] && ! grep -qxF "$MARCA_LANCADOR" "$LANCADOR" 2>/dev/null; then
    echo "Erro: $LANCADOR ja existe e nao foi criado pelo LogiDock; nada foi alterado." >&2
    echo "Mova ou apague esse arquivo e rode o instalador de novo." >&2
    exit 1
fi
if [ -e "$DESKTOP" ] && ! grep -qxF "$MARCA_DESKTOP" "$DESKTOP" 2>/dev/null; then
    echo "Erro: $DESKTOP ja existe e nao foi criado pelo LogiDock; nada foi alterado." >&2
    exit 1
fi

# ---- pacote e lancador
mkdir -p "$DADOS" "$BIN_DIR" "$DADOS/applications"
rm -rf "$DESTINO/logidock"
mkdir -p "$DESTINO"
cp -R "$AQUI/logidock" "$DESTINO/logidock"
find "$DESTINO/logidock" -name __pycache__ -type d -prune -exec rm -rf {} +

cat > "$LANCADOR" <<EOT
#!/bin/sh
$MARCA_LANCADOR
PYTHONPATH="$DESTINO\${PYTHONPATH:+:\$PYTHONPATH}" exec python3 -m logidock.main "\$@"
EOT
chmod 755 "$LANCADOR"

# ---- menu de aplicativos
{
    printf '%s\n' "$MARCA_DESKTOP"
    sed -e "s|@APP_ID@|$APP_ID|g" -e "s|^Exec=logidock\$|Exec=$LANCADOR|" \
        "$AQUI/data/io.github.kassiobraga.LogiDock.desktop.in"
} > "$DESKTOP"
chmod 644 "$DESKTOP"

# ---- icones
mkdir -p "$ICONES/scalable/apps"
cp "$AQUI/data/logidock.svg" "$ICONES/scalable/apps/$APP_ID.svg"
if command -v rsvg-convert >/dev/null 2>&1; then
    for t in 48 64 128 256; do
        mkdir -p "$ICONES/${t}x${t}/apps"
        rsvg-convert -w "$t" -h "$t" "$AQUI/data/logidock.svg" -o "$ICONES/${t}x${t}/apps/$APP_ID.png"
    done
else
    echo "aviso: sem rsvg-convert (pacote librsvg2-bin); so o icone SVG foi instalado." >&2
fi

command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$DADOS/applications" || true
command -v gtk-update-icon-cache >/dev/null 2>&1 && gtk-update-icon-cache -q -f -t "$ICONES" || true

echo "LogiDock instalado em $DESTINO"
echo "Comando: $LANCADOR"

# ---- regra udev opcional (teclado G213 RGB sem root)
if [ "$INSTALAR_UDEV" = 1 ]; then
    echo "Instalando regra udev em $UDEV_DESTINO (requer sudo)..."
    sudo install -Dm644 "$UDEV_ORIGEM" "$UDEV_DESTINO"
    sudo udevadm control --reload-rules
    sudo udevadm trigger
    echo "Regra udev instalada e recarregada."
else
    echo "Dica: para liberar o controle RGB do teclado Logitech G213 sem root, rode:"
    echo "  ./install.sh --udev"
fi

case ":$PATH:" in
    *":$BIN_DIR:"*) ;;
    *) echo "aviso: $BIN_DIR nao esta no PATH." >&2 ;;
esac
