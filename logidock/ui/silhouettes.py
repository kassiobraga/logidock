"""Handcrafted hardware SVG silhouettes and GTK4 vector preview widget for LogiDock."""

from __future__ import annotations

import re
from dataclasses import dataclass

import gi

gi.require_version("Rsvg", "2.0")
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Rsvg  # noqa: E402

_HEX_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
_MINT_ACCENT = "#2DD4A7"
_DEFAULT_G213_ZONES = [
    "#2DD4A7",
    "#26BA9A",
    "#209F8E",
    "#268486",
    "#336D7E",
]


@dataclass(frozen=True)
class _Palette:
    body: str
    raised: str
    recess: str
    keycap: str
    stroke: str
    highlight: str
    detail: str
    muted_led: str
    shadow: str


def _palette(dark: bool) -> _Palette:
    if dark:
        return _Palette(
            body="#222225",
            raised="#2A2A2E",
            recess="#161618",
            keycap="#2B2B30",
            stroke="rgba(255,255,255,0.13)",
            highlight="rgba(255,255,255,0.07)",
            detail="rgba(236,236,238,0.34)",
            muted_led="#343439",
            shadow="rgba(0,0,0,0.45)",
        )
    return _Palette(
        body="#E5E5E8",
        raised="#F2F2F4",
        recess="#D2D2D7",
        keycap="#F5F5F7",
        stroke="rgba(20,20,22,0.16)",
        highlight="rgba(255,255,255,0.72)",
        detail="rgba(28,28,30,0.34)",
        muted_led="#C4C4CA",
        shadow="rgba(0,0,0,0.14)",
    )


def _sanitize_hex(color: str | None, fallback: str = _MINT_ACCENT) -> str:
    if isinstance(color, str):
        candidate = color.strip()
        if _HEX_COLOR_RE.match(candidate):
            return candidate
    return fallback


class SvgPreview(Gtk.DrawingArea):
    """Crisp aspect-preserving vector SVG preview widget backed by librsvg."""

    def __init__(
        self,
        svg_str: str = "",
        content_width: int = 0,
        content_height: int = 0,
    ) -> None:
        super().__init__()
        self._svg_str: str = ""
        self._handle: Rsvg.Handle | None = None
        if content_width > 0:
            self.set_content_width(content_width)
        if content_height > 0:
            self.set_content_height(content_height)
        self.set_draw_func(self._on_draw)
        if svg_str:
            self.set_svg(svg_str)

    def set_svg(self, svg_str: str) -> None:
        """Update displayed SVG markup and schedule a crisp vector redraw."""
        if svg_str == self._svg_str and self._handle is not None:
            return
        self._svg_str = svg_str
        self._handle = (
            Rsvg.Handle.new_from_data(svg_str.encode("utf-8")) if svg_str else None
        )
        self.queue_draw()

    def _intrinsic_size(self, fallback_w: float, fallback_h: float) -> tuple[float, float]:
        assert self._handle is not None
        dims = self._handle.get_intrinsic_dimensions()
        if dims.out_has_viewbox and dims.out_viewbox.width > 0 and dims.out_viewbox.height > 0:
            return float(dims.out_viewbox.width), float(dims.out_viewbox.height)
        ok, px_w, px_h = self._handle.get_intrinsic_size_in_pixels()
        if ok and px_w > 0 and px_h > 0:
            return float(px_w), float(px_h)
        return fallback_w, fallback_h

    def _on_draw(self, _area: Gtk.DrawingArea, ctx, width: int, height: int) -> None:
        if self._handle is None or width <= 0 or height <= 0:
            return
        vb_w, vb_h = self._intrinsic_size(float(width), float(height))
        scale = min(width / vb_w, height / vb_h)
        draw_w = vb_w * scale
        draw_h = vb_h * scale

        viewport = Rsvg.Rectangle()
        viewport.x = (width - draw_w) / 2.0
        viewport.y = (height - draw_h) / 2.0
        viewport.width = draw_w
        viewport.height = draw_h
        self._handle.render_document(ctx, viewport)


def svg_g102(led_hex: str = _MINT_ACCENT, led_on: bool = True, dark: bool = True) -> str:
    """Return top-down SVG silhouette of a Logitech G102/G203 Prodigy mouse."""
    p = _palette(dark)
    accent = _sanitize_hex(led_hex) if led_on else p.muted_led

    glow_defs = ""
    rgb_glow_el = ""
    logo_glow_attr = ""
    if led_on:
        glow_defs = """
    <filter id="g102-glow" x="-35%" y="-35%" width="170%" height="170%">
      <feGaussianBlur in="SourceGraphic" stdDeviation="4.2" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>"""
        rgb_glow_el = (
            f'<path d="M 60 158 C 59 202, 74 228, 110 228 C 146 228, 161 202, 160 158" '
            f'fill="none" stroke="{accent}" stroke-width="6.5" stroke-linecap="round" '
            f'opacity="0.30" filter="url(#g102-glow)"/>'
        )
        logo_glow_attr = ' filter="url(#g102-glow)"'

    treads = "\n".join(
        f'  <line x1="104.5" y1="{y}" x2="115.5" y2="{y}" '
        f'stroke="{p.stroke}" stroke-width="1.2" stroke-linecap="round"/>'
        for y in (50, 54, 58, 62, 66, 70)
    )

    body_path = (
        "M 110 22 "
        "C 141 22, 160 44, 162 82 "
        "C 164 112, 168 134, 167 162 "
        "C 166 204, 149 238, 110 238 "
        "C 71 238, 54 204, 53 162 "
        "C 52 134, 56 112, 58 82 "
        "C 60 44, 79 22, 110 22 Z"
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 220 260">
  <defs>
    <linearGradient id="g102-body" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{p.raised}"/>
      <stop offset="100%" stop-color="{p.body}"/>
    </linearGradient>{glow_defs}
  </defs>

  <!-- Subtle grounding shadow -->
  <ellipse cx="110" cy="136" rx="60" ry="108" fill="{p.shadow}"/>

  <!-- Side thumb buttons (G4 / G5) on left flank -->
  <path d="M 55 104 L 50 106.5 C 48.5 107.2, 48.5 126.8, 50 127.5 L 55 130 Z"
        fill="{p.raised}" stroke="{p.stroke}" stroke-width="1.2"/>
  <path d="M 54 134 L 49.2 136.5 C 47.8 137.2, 47.8 154.8, 49.2 155.5 L 54 158 Z"
        fill="{p.raised}" stroke="{p.stroke}" stroke-width="1.2"/>

  <!-- Egg-shaped symmetrical main shell -->
  <path d="{body_path}" fill="url(#g102-body)" stroke="{p.stroke}" stroke-width="1.6"/>

  <!-- Split click plate contour & center divider -->
  <path d="M 57.5 100 Q 110 112 162.5 100"
        fill="none" stroke="{p.recess}" stroke-width="2.2" stroke-linecap="round"/>
  <path d="M 58 101.2 Q 110 113.2 162 101.2"
        fill="none" stroke="{p.highlight}" stroke-width="0.9" stroke-linecap="round"/>
  <line x1="110" y1="22.5" x2="110" y2="41"
        stroke="{p.recess}" stroke-width="2.2"/>

  <!-- Recessed center wheel + DPI island -->
  <rect x="99" y="40" width="22" height="63" rx="11"
        fill="{p.recess}" stroke="{p.stroke}" stroke-width="1"/>

  <!-- Textured scroll wheel -->
  <rect x="103" y="45" width="14" height="30" rx="5.5"
        fill="{p.raised}" stroke="{p.stroke}" stroke-width="1.2"/>
{treads}

  <!-- Pill-shaped DPI cycle button -->
  <rect x="105.5" y="82.5" width="9" height="14" rx="4.5"
        fill="{p.raised}" stroke="{p.stroke}" stroke-width="1.1"/>

  <!-- Subtle top highlight rim -->
  <path d="M 65 72 C 68 42, 84 27, 110 27 C 136 27, 152 42, 155 72"
        fill="none" stroke="{p.highlight}" stroke-width="1" stroke-linecap="round"/>

  <!-- Minimalist geometric Logitech G emblem in palm -->
  <g{logo_glow_attr}>
    <path d="M 118.5 162.5 A 10.5 10.5 0 1 0 120.5 170 L 120.5 168.5 L 111.5 168.5"
          fill="none" stroke="{accent}" stroke-width="2.4"
          stroke-linecap="round" stroke-linejoin="round"
          opacity="{"0.92" if led_on else "0.55"}"/>
  </g>

  <!-- Iconic U-shaped LIGHTSYNC RGB strip -->
  {rgb_glow_el}
  <path d="M 60 158 C 59 202, 74 228, 110 228 C 146 228, 161 202, 160 158"
        fill="none" stroke="{accent}" stroke-width="3.2" stroke-linecap="round"/>
</svg>
"""


def _normalize_zones(zone_colors: list[str] | None) -> list[str]:
    if not zone_colors:
        return list(_DEFAULT_G213_ZONES)
    cleaned = [_sanitize_hex(c, _DEFAULT_G213_ZONES[i % 5]) for i, c in enumerate(zone_colors[:5])]
    while len(cleaned) < 5:
        cleaned.append(cleaned[-1])
    return cleaned


def _g213_key_rects() -> list[tuple[float, float, float, float]]:
    """Return (x, y, width, height) tuples for an ANSI full-size G213 layout."""
    u = 21.8
    gap = 2.2
    row_h = 13.4
    x_main = 30.2
    y_rows = [38.5, 55.5, 71.5, 87.5, 103.5, 119.5]

    rects: list[tuple[float, float, float, float]] = []

    def add_row(x_start: float, y: float, widths_u: list[float], height: float = row_h) -> None:
        cursor = x_start
        for w_u in widths_u:
            if w_u < 0:
                cursor += (-w_u) * u
                continue
            rects.append((cursor, y, w_u * u - gap, height))
            cursor += w_u * u

    # Main alpha + F-row (each row = 15u)
    add_row(x_main, y_rows[0], [1, -1, 1, 1, 1, 1, -0.5, 1, 1, 1, 1, -0.5, 1, 1, 1, 1])
    add_row(x_main, y_rows[1], [1] * 13 + [2.0])
    add_row(x_main, y_rows[2], [1.5] + [1] * 12 + [1.5])
    add_row(x_main, y_rows[3], [1.75] + [1] * 11 + [2.25])
    add_row(x_main, y_rows[4], [2.25] + [1] * 10 + [2.75])
    add_row(x_main, y_rows[5], [1.25, 1.25, 1.25, 6.25, 1.25, 1.25, 1.25, 1.25])

    # Nav + arrow cluster (3u)
    x_nav = x_main + 15 * u + 11.0
    for r in (0, 1, 2, 5):
        add_row(x_nav, y_rows[r], [1, 1, 1])
    add_row(x_nav, y_rows[4], [-1, 1])

    # Full numpad (4u)
    x_num = x_nav + 3 * u + 11.0
    add_row(x_num, y_rows[1], [1, 1, 1, 1])
    add_row(x_num, y_rows[2], [1, 1, 1])
    add_row(x_num, y_rows[3], [1, 1, 1])
    add_row(x_num, y_rows[4], [1, 1, 1])
    add_row(x_num, y_rows[5], [2.0, 1])
    # Tall numpad '+' and 'Enter'
    rects.append((x_num + 3 * u, y_rows[2], u - gap, (y_rows[3] - y_rows[2]) + row_h))
    rects.append((x_num + 3 * u, y_rows[4], u - gap, (y_rows[5] - y_rows[4]) + row_h))

    return rects


def svg_g213(
    zone_colors: list[str] | None = None,
    led_on: bool = True,
    dark: bool = True,
) -> str:
    """Return top-down SVG silhouette of a Logitech G213 Prodigy keyboard."""
    p = _palette(dark)
    zones = _normalize_zones(zone_colors)

    keywell_x, keywell_y = 26.0, 35.5
    keywell_w, keywell_h = 508.0, 100.5
    zone_w = keywell_w / 5.0

    glow_defs = ""
    zone_underlay = ""
    if led_on:
        glow_defs = """
    <filter id="g213-glow" x="-10%" y="-25%" width="120%" height="150%">
      <feGaussianBlur stdDeviation="5.5"/>
    </filter>
    <clipPath id="g213-well-clip">
      <rect x="26" y="35.5" width="508" height="100.5" rx="4"/>
    </clipPath>"""
        bands = "\n".join(
            f'    <rect x="{keywell_x + i * zone_w - 3:.1f}" y="{keywell_y + 1:.1f}" '
            f'width="{zone_w + 6:.1f}" height="{keywell_h - 2:.1f}" '
            f'fill="{zones[i]}" opacity="{"0.48" if dark else "0.40"}" filter="url(#g213-glow)"/>'
            for i in range(5)
        )
        zone_underlay = f'  <g clip-path="url(#g213-well-clip)">\n{bands}\n  </g>'

    keys_svg: list[str] = []
    for kx, ky, kw, kh in _g213_key_rects():
        cx = kx + kw * 0.5
        zone_idx = min(4, max(0, int((cx - keywell_x) / zone_w)))
        z_color = zones[zone_idx]
        if led_on:
            keys_svg.append(
                f'  <rect x="{kx:.1f}" y="{ky:.1f}" width="{kw:.1f}" height="{kh:.1f}" '
                f'rx="2.1" fill="{p.keycap}" stroke="{p.stroke}" stroke-width="0.75"/>'
                f'<line x1="{kx + 2.4:.1f}" y1="{ky + 1.4:.1f}" '
                f'x2="{kx + kw - 2.4:.1f}" y2="{ky + 1.4:.1f}" '
                f'stroke="{z_color}" stroke-width="1.15" stroke-linecap="round" '
                f'opacity="{"0.82" if dark else "0.72"}"/>'
            )
        else:
            keys_svg.append(
                f'  <rect x="{kx:.1f}" y="{ky:.1f}" width="{kw:.1f}" height="{kh:.1f}" '
                f'rx="2.1" fill="{p.keycap}" stroke="{p.stroke}" stroke-width="0.75"/>'
            )

    # Top-right dedicated media & utility controls (Game Mode, Backlight, Media, Volume)
    util_buttons = [
        (398.0, 23.0, 12.0, 8.0),  # Game Mode
        (414.0, 23.0, 12.0, 8.0),  # Backlight toggle
    ]
    media_buttons = [
        (444.0, 23.0, 11.0, 8.0),  # Play/Pause
        (457.5, 23.0, 11.0, 8.0),  # Stop
        (471.0, 23.0, 11.0, 8.0),  # Prev
        (484.5, 23.0, 11.0, 8.0),  # Next
        (500.5, 23.0, 9.5, 8.0),   # Mute
        (512.0, 23.0, 9.5, 8.0),   # Vol-
        (523.5, 23.0, 9.5, 8.0),   # Vol+
    ]
    top_btns_svg = "\n".join(
        f'  <rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="2.5" '
        f'fill="{p.keycap}" stroke="{p.stroke}" stroke-width="0.8"/>'
        for bx, by, bw, bh in (util_buttons + media_buttons)
    )

    # Lock indicator LEDs (Num, Caps, Scroll)
    led_accent = zones[3] if led_on else p.muted_led
    lock_leds = "\n".join(
        f'  <circle cx="{lx}" cy="27" r="1.6" fill="{led_accent if i == 0 else p.muted_led}"/>'
        for i, lx in enumerate((368, 376, 384))
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 190">
  <defs>
    <linearGradient id="g213-chassis" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{p.raised}"/>
      <stop offset="100%" stop-color="{p.body}"/>
    </linearGradient>
    <linearGradient id="g213-palm" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{p.body}"/>
      <stop offset="100%" stop-color="{p.raised}"/>
    </linearGradient>{glow_defs}
  </defs>

  <!-- Grounding shadow -->
  <rect x="16" y="16" width="528" height="164" rx="10" fill="{p.shadow}"/>

  <!-- Upper keyboard chassis with subtle beveled corners -->
  <path d="M 22 14 L 538 14 L 545 21 L 545 137 L 15 137 L 15 21 Z"
        fill="url(#g213-chassis)" stroke="{p.stroke}" stroke-width="1.3" stroke-linejoin="round"/>

  <!-- Integrated contoured wrist/palm rest -->
  <path d="M 15 137 L 545 137 L 545 162 Q 545 176 529 176 L 31 176 Q 15 176 15 162 Z"
        fill="url(#g213-palm)" stroke="{p.stroke}" stroke-width="1.3" stroke-linejoin="round"/>
  <line x1="16" y1="137" x2="544" y2="137" stroke="{p.recess}" stroke-width="1.6"/>
  <line x1="16" y1="138.2" x2="544" y2="138.2" stroke="{p.highlight}" stroke-width="0.8"/>

  <!-- Minimal top-left Logitech G mark -->
  <path d="M 35 24 A 3.8 3.8 0 1 0 36 27.5 L 32.5 27.5"
        fill="none" stroke="{zones[0] if led_on else p.detail}"
        stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>

  <!-- Recessed keywell plate -->
  <rect x="{keywell_x}" y="{keywell_y}" width="{keywell_w}" height="{keywell_h}" rx="4"
        fill="{p.recess}" stroke="{p.stroke}" stroke-width="0.9"/>

  <!-- 5-zone backlit RGB underglow -->
{zone_underlay}

  <!-- Top lock LEDs & dedicated media controls -->
{lock_leds}
{top_btns_svg}

  <!-- Full-size ANSI keycap grid -->
{chr(10).join(keys_svg)}
</svg>
"""


def svg_c525(active: bool = True, dark: bool = True) -> str:
    """Return front-facing SVG silhouette of a Logitech C525 Fold-and-Go webcam."""
    p = _palette(dark)
    led_fill = _MINT_ACCENT if active else p.muted_led
    sheen_opacity = "0.55" if active else "0.22"

    glow_defs = ""
    led_halo = ""
    if active:
        glow_defs = """
    <filter id="c525-led-glow" x="-80%" y="-80%" width="260%" height="260%">
      <feGaussianBlur stdDeviation="2.4" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>"""
        led_halo = (
            f'<circle cx="151" cy="52" r="5" fill="{_MINT_ACCENT}" '
            f'opacity="0.32" filter="url(#c525-led-glow)"/>'
        )

    # 2x4 microphone grille dot matrix on right side of camera head
    mic_dots = "\n".join(
        f'  <circle cx="{168 + col * 6}" cy="{56 + row * 6}" r="1.25" fill="{p.recess}"/>'
        for row in range(2)
        for col in range(4)
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 260 175">
  <defs>
    <linearGradient id="c525-head" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{p.raised}"/>
      <stop offset="100%" stop-color="{p.body}"/>
    </linearGradient>
    <radialGradient id="c525-glass" cx="42%" cy="38%" r="60%">
      <stop offset="0%" stop-color="#1E2C2A"/>
      <stop offset="55%" stop-color="#0E1113"/>
      <stop offset="100%" stop-color="#070809"/>
    </radialGradient>{glow_defs}
  </defs>

  <!-- Grounding shadow under clip base -->
  <ellipse cx="130" cy="154" rx="56" ry="6" fill="{p.shadow}"/>

  <!-- Compact folding hinge + monitor clip base -->
  <path d="M 78 134 L 182 134 L 188 148 Q 188 153 181 153 L 79 153 Q 72 153 72 148 Z"
        fill="{p.body}" stroke="{p.stroke}" stroke-width="1.4" stroke-linejoin="round"/>
  <rect x="86" y="114" width="88" height="20" rx="5"
        fill="{p.raised}" stroke="{p.stroke}" stroke-width="1.3"/>
  <line x1="88" y1="134" x2="172" y2="134" stroke="{p.recess}" stroke-width="2"/>

  <!-- Swivel neck joint -->
  <rect x="117" y="95" width="26" height="20" rx="4"
        fill="{p.body}" stroke="{p.stroke}" stroke-width="1.3"/>
  <line x1="119" y1="104" x2="141" y2="104" stroke="{p.recess}" stroke-width="1.6"/>

  <!-- Rounded-rectangle camera head + subtle brushed bezel -->
  <rect x="58" y="23" width="144" height="74" rx="16"
        fill="url(#c525-head)" stroke="{p.stroke}" stroke-width="1.6"/>
  <rect x="64" y="29" width="132" height="62" rx="12"
        fill="none" stroke="{p.highlight}" stroke-width="1"/>

  <!-- Slightly left-of-center multi-ring glass lens assembly -->
  <circle cx="114" cy="60" r="24.5" fill="{p.recess}" stroke="{p.stroke}" stroke-width="1.3"/>
  <circle cx="114" cy="60" r="20" fill="{p.body}" stroke="{p.highlight}" stroke-width="0.9"/>
  <circle cx="114" cy="60" r="15.5" fill="{p.recess}" stroke="{p.stroke}" stroke-width="1"/>
  <circle cx="114" cy="60" r="11.2" fill="url(#c525-glass)" stroke="{p.stroke}" stroke-width="0.8"/>

  <!-- Optical mint sheen + glass glint -->
  <path d="M 106.5 55.5 A 8.5 8.5 0 0 1 118.5 51.5"
        fill="none" stroke="{_MINT_ACCENT}" stroke-width="1.6"
        stroke-linecap="round" opacity="{sheen_opacity}"/>
  <circle cx="118.8" cy="64.5" r="1.4" fill="#ECECEE" opacity="0.55"/>

  <!-- Status LED dot beside lens -->
  {led_halo}
  <circle cx="151" cy="52" r="2.7" fill="{led_fill}"/>

  <!-- 2x4 microphone grille dot matrix -->
{mic_dots}
</svg>
"""


def svg_mini_icon(kind: str, dark: bool = True, active: bool = False) -> str:
    """Return an ultra-clean 28x28 silhouette icon for sidebar device rows."""
    if dark:
        stroke = "#ECECEE" if active else "#9E9EA6"
        fill = "rgba(45,212,167,0.14)" if active else "rgba(236,236,238,0.06)"
    else:
        stroke = "#1C1C1E" if active else "#686870"
        fill = "rgba(45,212,167,0.16)" if active else "rgba(28,28,30,0.05)"

    accent = _MINT_ACCENT if active else stroke

    if kind == "mouse":
        body = (
            f'<path d="M 14 4 C 18.6 4, 21 7.4, 21 13.5 C 21 19.8, 18.6 24, 14 24 '
            f'C 9.4 24, 7 19.8, 7 13.5 C 7 7.4, 9.4 4, 14 4 Z" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="1.7" stroke-linejoin="round"/>'
            f'<line x1="14" y1="7.8" x2="14" y2="11.5" '
            f'stroke="{accent}" stroke-width="1.8" stroke-linecap="round"/>'
            f'<path d="M 10.6 18.8 Q 14 21 17.4 18.8" fill="none" '
            f'stroke="{accent}" stroke-width="1.5" stroke-linecap="round"/>'
        )
    elif kind == "keyboard":
        body = (
            f'<rect x="3" y="7" width="22" height="14" rx="2.6" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="1.7"/>'
            f'<line x1="6.2" y1="11" x2="21.8" y2="11" stroke="{stroke}" stroke-width="1.4" '
            f'stroke-linecap="round" stroke-dasharray="2.2 1.8"/>'
            f'<line x1="6.2" y1="14.2" x2="21.8" y2="14.2" stroke="{stroke}" stroke-width="1.4" '
            f'stroke-linecap="round" stroke-dasharray="2.2 1.8"/>'
            f'<line x1="8.5" y1="17.5" x2="19.5" y2="17.5" stroke="{accent}" stroke-width="1.6" '
            f'stroke-linecap="round"/>'
        )
    elif kind == "webcam":
        body = (
            f'<rect x="4" y="6" width="20" height="11.5" rx="3.4" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="1.7"/>'
            f'<circle cx="11.5" cy="11.8" r="3" fill="none" stroke="{accent}" stroke-width="1.6"/>'
            f'<circle cx="18.2" cy="10.2" r="1.1" fill="{accent}"/>'
            f'<path d="M 11.5 17.5 L 11.5 20.5 M 8 21.5 L 20 21.5" fill="none" '
            f'stroke="{stroke}" stroke-width="1.7" stroke-linecap="round"/>'
        )
    else:
        raise ValueError(f"Unknown mini icon kind: {kind!r}")

    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 28 28">\n  {body}\n</svg>\n'
