# LogiDock

Central unificada e nativa para periféricos **Logitech** no Linux (GTK4 + Libadwaita + Flatpak).

Inspirado na experiência visual de **Logitech G Hub / Options+ / Logi Tune**, construído com arquitetura modular para controlar mouses, teclados e webcams Logitech em um único aplicativo leve — sem precisar de Wine ou editar arquivos YAML na mão.

## Dispositivos suportados (v0.1.0)

| Categoria | Dispositivo testado | Backend | Recursos iniciais |
| :--- | :--- | :--- | :--- |
| **Mouse** | Logitech G102 / G203 LIGHTSYNC (`046d:c092`) *(e qualquer mouse suportado pelo `libratbag`)* | D-Bus `org.freedesktop.ratbag1` | Estágios de DPI, DPI ativo, taxa de polling (Hz), modo/cor/brilho do LED RGB |
| **Teclado** | Logitech G213 Prodigy (`046d:c336`) | HID++ via `/dev/hidraw*` | Cor fixa, 5 zonas RGB individuais, efeito respiração e ciclo de cores |
| **Webcam** | Logitech HD Webcam C525 (`046d:0826`) *(e webcams UVC/V4L2)* | Linux V4L2 (`ioctl` nativo) | Brilho, contraste, saturação, nitidez, ganho, exposição, foco, balanço de branco, frequência 50/60 Hz |

## Roadmap

- [x] v0.1.0 — Estrutura modular GTK4/Libadwaita + detecção automática + controle real de G102, G213 e Webcam C525
- [ ] v0.2.0 — Remapeamento visual de botões do mouse (layout clicável) + perfis automáticos por janela ativa (Cinnamon X11 / GNOME / KDE)
- [ ] v0.3.0 — Preview de vídeo ao vivo da webcam (GStreamer/GTK4) + salvar e restaurar presets no boot
- [ ] v0.4.0 — Bandeja do sistema (tray) + suporte modular para linha MX (HID++ 2.0 Bolt/Bluetooth) e empacotamento Flatpak via GitHub Actions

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
