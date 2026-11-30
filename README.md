# LogiDock

Central unificada e nativa para periféricos **Logitech** no Linux (GTK4 + Libadwaita + Flatpak).

Inspirado na experiência visual de **Logitech G Hub / Options+ / Logi Tune**, construído com arquitetura modular para controlar mouses, teclados e webcams Logitech em um único aplicativo leve — sem precisar de Wine ou editar arquivos YAML na mão.

## Dispositivos suportados (v0.2.0)

| Categoria | Dispositivo | Backend | Recursos |
| :--- | :--- | :--- | :--- |
| **Mouse** | **Logitech G102** (`046d:c092`) *(e mouses `libratbag`)* | D-Bus `org.freedesktop.ratbag1` | Silhueta SVG com arco LIGHTSYNC ao vivo, estágios de DPI, taxa de polling (Hz), modo/cor/brilho RGB |
| **Teclado** | **Logitech G213** (`046d:c336`) | HID++ via `/dev/hidraw*` | Silhueta SVG com 5 zonas RGB ao vivo, cor fixa, presets rápidos, respiração e ciclo de cores |
| **Webcam** | **Webcam C525** (`046d:0826`) *(e webcams UVC/V4L2)* | Linux V4L2 (`ioctl` nativo) | Silhueta SVG, controles em tempo real (brilho, contraste, saturação, nitidez, 50/60 Hz, foco, exposição) |

## Identidade Visual

Segue o mesmo padrão visual do **Capture** (`io.github.kassiobraga.Capture`): paleta grafite neutra (`#1C1C1E` / `#242426` / `#141416`) com acento menta (`#2DD4A7`), modo Escuro e Claro com alternância ao vivo, silhuetas vetoriais de hardware e ícone no mesmo estilo.

## Roadmap

- [x] v0.1.0 — Estrutura modular GTK4/Libadwaita + detecção automática + backends reais (G102, G213, C525)
- [x] v0.2.0 — Identidade visual família Capture (Escuro/Claro), silhuetas SVG interativas de hardware e nomes limpos
- [ ] v0.3.0 — Remapeamento visual de botões no G102 + perfis automáticos por janela ativa (Cinnamon X11)
- [ ] v0.4.0 — Preview de vídeo ao vivo da Webcam C525 + salvar presets no boot + build Flatpak via GitHub Actions

## Executando em desenvolvimento (sem compilar)

```bash
./bin/logidock
```

## Regra `udev` (necessária para controlar o RGB do teclado G213 sem root)

```bash
sudo cp data/udev/99-logidock-logitech.rules /etc/udev/rules.d/
sudo udevadm control --reload-rules && sudo udevadm trigger
```

*(O Mouse G102 já funciona sem essa regra via `ratbagd`, e a Webcam C525 já funciona via grupo `video`.)*

## Build Flatpak

```bash
flatpak-builder --user --install --force-clean build-dir io.github.kassiobraga.LogiDock.yml
flatpak run io.github.kassiobraga.LogiDock
```

## Licença

MIT — projeto independente sem afiliação com a Logitech.
