# LogiDock

Central unificada para periféricos Logitech no Linux, feita em Python com GTK 4 e libadwaita.
Configure DPI, taxa de polling, iluminação RGB em 5 zonas e ajustes de webcam V4L2
numa interface nativa — sem daemon pesado nem arquivos YAML.

| Dark | Clean |
|---|---|
| ![Aba do mouse Logitech G102 no tema escuro](docs/captura-mouse.png) | ![Aba do mouse Logitech G102 no tema claro](docs/captura-mouse-claro.png) |
| ![Aba do teclado Logitech G213 no tema escuro](docs/captura-teclado.png) | ![Aba do teclado Logitech G213 no tema claro](docs/captura-teclado-claro.png) |
| ![Aba da Webcam C525 no tema escuro](docs/captura-webcam.png) | ![Aba da Webcam C525 no tema claro](docs/captura-webcam-claro.png) |

Site animado e demonstração interativa: [kassiobraga.github.io/logidock](https://kassiobraga.github.io/logidock/) *(projeto independente de código aberto, sem afiliação com a Logitech)*

## Recursos

- **Mouse Logitech G102 / G203** *(e mouses compatíveis com `libratbag`)* via D-Bus `org.freedesktop.ratbag1`:
  estágios de DPI com slider em passos exatos de hardware ou valor digitado, taxa de polling até 1000 Hz
  e iluminação LIGHTSYNC com preview animado na silhueta.
- **Teclado Logitech G213 Prodigy** via HID++ (`/dev/hidraw*`):
  controle direto das 5 zonas RGB, presets rápidos, efeitos Ciclo de cores e Respiração ao vivo
  na silhueta e escala real de brilho.
- **Webcam C525** *(e webcams UVC/V4L2)* via `ioctl` nativo:
  17 controles em tempo real (brilho, contraste, saturação, nitidez, temperatura de cor,
  exposição, foco, 50/60 Hz e Pan/Tilt/Zoom) com bloqueio inteligente Auto/Manual.
- **Silhuetas 2D técnicas ao vivo**: desenhos vetoriais limpos de cada periférico reagindo
  instantaneamente às cores, brilho e animações configuradas.
- **Sem root no dia a dia**: mouse via `ratbagd`, webcam via V4L2 nativo e teclado via regra `udev`
  de um comando.
- **Identidade visual da família Capture**: cinzas grafite neutros, acento verde-água e temas
  Escuro (Dark) e Claro (Clean) com alternância instantânea.

## Instalação

### Instalação rápida (recomendada)

#### Requisitos

- Python 3.10 ou mais novo, **GTK 4.12 ou mais novo**, **libadwaita 1.4 ou mais nova**,
  `Rsvg 2.0` (`gir1.2-rsvg-2.0`) e `cairo` (`python3-cairo`). O instalador confere as versões.
- Para o mouse G102: serviço `ratbagd` ativo (`sudo apt install ratbagd`).
- `rsvg-convert` (`librsvg2-bin`) é opcional e gera os ícones PNG no menu.

No Debian, Ubuntu e Linux Mint:

```sh
sudo apt install python3-gi python3-gi-cairo python3-cairo \
    gir1.2-gtk-4.0 gir1.2-adw-1 gir1.2-rsvg-2.0 ratbagd librsvg2-bin
```

#### Instalar em `~/.local`

A instalação é só para o seu usuário, em `~/.local`, sem `sudo`:

```sh
git clone https://github.com/kassiobraga/logidock.git
cd logidock
./install.sh
```

Para liberar o controle RGB do teclado Logitech G213 sem root (instala `data/udev/99-logidock-logitech.rules`
em `/etc/udev/rules.d/` e recarrega as regras):

```sh
./install.sh --udev
```

O instalador coloca os arquivos em:

| O quê | Onde |
| --- | --- |
| programa | `~/.local/share/io.github.kassiobraga.LogiDock/` |
| comando | `~/.local/bin/logidock` |
| item de menu | `~/.local/share/applications/io.github.kassiobraga.LogiDock.desktop` |
| ícones | `~/.local/share/icons/hicolor/.../io.github.kassiobraga.LogiDock.(svg\|png)` |
| regra udev *(com `--udev`)* | `/etc/udev/rules.d/99-logidock-logitech.rules` |

Certifique-se de que `~/.local/bin` está no `PATH`.

#### Desinstalação

```sh
./uninstall.sh
```

Remove o programa, o comando, o item de menu e os ícones criados pelo LogiDock.
Suas preferências em `~/.config/logidock` são mantidas.

### Pacote Flatpak

1. Baixe `LogiDock.flatpak` na página de
   [Releases](https://github.com/kassiobraga/logidock/releases) (ou nos artefatos do GitHub Actions).
2. Instale para o seu usuário:

   ```sh
   flatpak install --user LogiDock.flatpak
   flatpak run io.github.kassiobraga.LogiDock
   ```

Para controlar o RGB do teclado G213 sem root dentro do Flatpak, instale a regra `udev` uma única vez:

```sh
sudo install -Dm644 data/udev/99-logidock-logitech.rules /etc/udev/rules.d/99-logidock-logitech.rules
sudo udevadm control --reload-rules && sudo udevadm trigger
```

Para construir o Flatpak localmente:

```sh
flatpak-builder --user --install --force-clean build-dir flatpak/io.github.kassiobraga.LogiDock.yml
```

## Desenvolvimento

Para rodar direto do repositório sem instalar:

```sh
./bin/logidock
```

## Estrutura

```
logidock/            pacote Python (app, window, backends ratbag/HID++/V4L2, ui, silhuetas)
data/                ícone SVG, .desktop.in, metainfo.xml.in e regra udev
flatpak/             manifesto Flatpak e página web (flatpak/site/index.html)
docs/                capturas de tela do README e do site
.github/workflows/   build Flatpak e publicação no GitHub Pages
install.sh           instalação local (e regra udev opcional com --udev)
uninstall.sh         remoção local
```

## Roadmap

- **0.2** *(disponível)*: suporte completo ao Logitech G102, G213 (5 zonas RGB) e Webcam C525, silhuetas 2D técnicas e temas Escuro/Claro.
- **0.3** *(próxima)*: remapeamento visual de botões do mouse e perfis automáticos por aplicativo.
- **0.4**: preview de vídeo ao vivo da webcam dentro da aba C525 e suporte a novos mouses Logitech (MX Master / G Pro).
- **1.0**: repositório Flatpak assinado com atualização automática e publicação no Flathub.

## Licença

MIT — projeto independente sem afiliação com a Logitech. Veja o arquivo [LICENSE](LICENSE).
