"""Handcrafted hardware SVG silhouettes and GTK4 vector preview widget for LogiDock."""

from __future__ import annotations

import re
from dataclasses import dataclass

import gi

gi.require_version("Rsvg", "2.0")
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Rsvg  # noqa: E402

_HEX_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
_ACCENT_DARK = "#22B8FF"
_ACCENT_LIGHT = "#0284C7"
_MINT_ACCENT = _ACCENT_DARK
_DEFAULT_G213_ZONES = (
    "#22B8FF",
    "#0EA5E9",
    "#3B82F6",
    "#6366F1",
    "#22D3EE",
)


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


def svg_g102(
    led_hex: str = _MINT_ACCENT,
    led_on: bool = True,
    dark: bool = True,
    brightness: float = 1.0,
) -> str:
    """Return flat 2D technical top-down SVG silhouette of a Logitech G102 mouse."""
    level = max(0.0, min(1.0, float(brightness)))
    active = bool(led_on) and level > 0.01

    body_fill = "#232327" if dark else "#EAEAEF"
    outline = "rgba(236,236,238,0.55)" if dark else "rgba(28,28,30,0.55)"
    detail = "rgba(236,236,238,0.34)" if dark else "rgba(28,28,30,0.34)"
    muted_led = "rgba(236,236,238,0.16)" if dark else "rgba(28,28,30,0.16)"
    muted_base = "#ECECEE" if dark else "#1C1C1E"

    body_path = (
        "M 103 28 "
        "L 117 28 "
        "L 156 45.1 "
        "Q 158.5 46.2, 159.2 49 "
        "C 163.5 78, 172 112, 172 140 "
        "C 172 192, 150 246, 110 246 "
        "C 70 246, 48 192, 48 140 "
        "C 48 112, 56.5 78, 60.8 49 "
        "Q 61.5 46.2, 64 45.1 "
        "Z"
    )

    # Mathematically parallel inward offset (4.6px) along the lower contour of body_path
    strip_path = (
        "M 53.8 158.0 "
        "C 58.9 203.8, 79.8 241.3, 110.0 241.3 "
        "C 140.2 241.3, 161.1 203.8, 166.2 158.0"
    )

    # Geometric Logitech G emblem centered at (110, 198):
    # left 180-degree thick arc (R=11.5, r=6.3) + right angular hook block
    g_arc_path = (
        "M 110 186.5 "
        "A 11.5 11.5 0 1 0 110 209.5 "
        "L 110 204.3 "
        "A 6.3 6.3 0 1 1 110 191.7 "
        "Z"
    )
    g_hook_path = (
        "M 110.4 196.4 "
        "L 121.2 196.4 "
        "L 121.2 207.2 "
        "L 116.2 207.2 "
        "L 116.2 201.3 "
        "L 110.4 201.3 "
        "Z"
    )

    capsule_path = (
        "M 101 28.9 "
        "L 103 28 "
        "L 117 28 "
        "L 119 28.9 "
        "L 119 103 "
        "A 9 9 0 0 1 101 103 "
        "Z"
    )

    treads = "\n".join(
        f'  <line x1="106" y1="{y}" x2="114" y2="{y}" '
        f'stroke="{detail}" stroke-width="1.15" stroke-linecap="round"/>'
        for y in (52, 57, 62, 67, 72)
    )

    if active:
        accent = _sanitize_hex(led_hex)
        core_op = 0.22 + 0.78 * level
        glow_op = (0.38 if dark else 0.28) * level
        ambient_op = (0.16 if dark else 0.11) * level
        blur_strip = 2.6 + 2.4 * level
        blur_logo = 2.0 + 1.8 * level
        defs = f"""
  <defs>
    <clipPath id="g102-body-clip">
      <path d="{body_path}"/>
    </clipPath>
    <linearGradient id="g102-strip-fade" x1="0" y1="158" x2="0" y2="242" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{accent}" stop-opacity="0"/>
      <stop offset="18%" stop-color="{accent}" stop-opacity="0.72"/>
      <stop offset="45%" stop-color="{accent}" stop-opacity="1"/>
      <stop offset="100%" stop-color="{accent}" stop-opacity="1"/>
    </linearGradient>
    <radialGradient id="g102-tail-wash" cx="110" cy="238" r="64" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{accent}" stop-opacity="{ambient_op:.3f}"/>
      <stop offset="100%" stop-color="{accent}" stop-opacity="0"/>
    </radialGradient>
    <filter id="g102-strip-glow" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur in="SourceGraphic" stdDeviation="{blur_strip:.2f}"/>
    </filter>
    <filter id="g102-logo-glow" x="-50%" y="-50%" width="200%" height="200%">
      <feGaussianBlur in="SourceGraphic" stdDeviation="{blur_logo:.2f}"/>
    </filter>
  </defs>"""
        rgb_layer = f"""
  <!-- LIGHTSYNC parallel rim strip + Logitech G emblem (clipped inside shell) -->
  <g clip-path="url(#g102-body-clip)">
    <rect x="44" y="150" width="132" height="100" fill="url(#g102-tail-wash)"/>
    <path d="{strip_path}" fill="none" stroke="url(#g102-strip-fade)"
          stroke-width="6.4" stroke-linecap="round"
          opacity="{glow_op:.3f}" filter="url(#g102-strip-glow)"/>
    <path d="{strip_path}" fill="none" stroke="url(#g102-strip-fade)"
          stroke-width="2.1" stroke-linecap="round" opacity="{core_op:.3f}"/>
    <g fill="{accent}" opacity="{glow_op:.3f}" filter="url(#g102-logo-glow)">
      <path d="{g_arc_path}"/>
      <path d="{g_hook_path}"/>
    </g>
    <g fill="{accent}" opacity="{core_op:.3f}">
      <path d="{g_arc_path}"/>
      <path d="{g_hook_path}"/>
    </g>
  </g>"""
    else:
        defs = f"""
  <defs>
    <clipPath id="g102-body-clip">
      <path d="{body_path}"/>
    </clipPath>
    <linearGradient id="g102-strip-muted" x1="0" y1="158" x2="0" y2="242" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{muted_base}" stop-opacity="0"/>
      <stop offset="22%" stop-color="{muted_base}" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="{muted_base}" stop-opacity="0.18"/>
    </linearGradient>
  </defs>"""
        rgb_layer = f"""
  <!-- LIGHTSYNC muted strip + Logitech G emblem -->
  <g clip-path="url(#g102-body-clip)">
    <path d="{strip_path}" fill="none" stroke="url(#g102-strip-muted)"
          stroke-width="1.8" stroke-linecap="round"/>
    <g fill="{muted_led}">
      <path d="{g_arc_path}"/>
      <path d="{g_hook_path}"/>
    </g>
  </g>"""

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 220 268">{defs}
  <!-- Cable and 3-rib strain relief stub -->
  <line x1="110" y1="2" x2="110" y2="10" stroke="{outline}" stroke-width="2.2" stroke-linecap="round"/>
  <rect x="108" y="10" width="4" height="19" fill="{body_fill}" stroke="{outline}" stroke-width="1.3"/>
  <rect x="104" y="10.5" width="12" height="3.6" rx="1.4" fill="{body_fill}" stroke="{outline}" stroke-width="1.3"/>
  <rect x="104" y="16.2" width="12" height="3.6" rx="1.4" fill="{body_fill}" stroke="{outline}" stroke-width="1.3"/>
  <rect x="104" y="21.9" width="12" height="3.6" rx="1.4" fill="{body_fill}" stroke="{outline}" stroke-width="1.3"/>

  <!-- Two slim side thumb buttons flush along left flank -->
  <path d="M 48.2 96 L 54 96 L 54 122 L 45.2 122 Q 44.2 122, 44.4 120.4 L 46.8 97.6 Q 47 96, 48.2 96 Z"
        fill="{body_fill}" stroke="{outline}" stroke-width="1.5" stroke-linejoin="round"/>
  <rect x="44" y="127" width="10" height="25" rx="2.2" fill="{body_fill}" stroke="{outline}" stroke-width="1.5"/>

  <!-- Flat 2D outer body fill -->
  <path d="{body_path}" fill="{body_fill}"/>{rgb_layer}

  <!-- Crisp outer body outline on top so glow stays cleanly inside -->
  <path d="{body_path}" fill="none" stroke="{outline}" stroke-width="2" stroke-linejoin="round"/>

  <!-- Diagonal L/R click seam lines -->
  <line x1="101" y1="102" x2="49.2" y2="124.1" stroke="{detail}" stroke-width="1.35" stroke-linecap="round"/>
  <line x1="119" y1="102" x2="170.8" y2="124.1" stroke="{detail}" stroke-width="1.35" stroke-linecap="round"/>

  <!-- Center vertical capsule (scroll wheel + DPI button) -->
  <path d="{capsule_path}" fill="none" stroke="{detail}" stroke-width="1.3" stroke-linejoin="round"/>
  <rect x="104" y="46" width="12" height="32" rx="4.5" fill="none" stroke="{outline}" stroke-width="1.35"/>
{treads}
  <rect x="105" y="87" width="10" height="18" rx="5" fill="none" stroke="{outline}" stroke-width="1.25"/>
  <circle cx="110" cy="96" r="1.35" fill="{outline}"/>
</svg>
"""


def _normalize_zones(zone_colors: list[str] | None) -> list[str]:
    if not zone_colors:
        return list(_DEFAULT_G213_ZONES)
    cleaned = [_sanitize_hex(c, _DEFAULT_G213_ZONES[i % 5]) for i, c in enumerate(zone_colors[:5])]
    while len(cleaned) < 5:
        cleaned.append(cleaned[-1])
    return cleaned


def _g213_key_layout() -> tuple[
    list[tuple[float, float, float, float]],
    list[tuple[str, float]],
    float,
    float,
    list[float],
]:
    """Return ABNT2 full-size G213 key rects, custom L-Enter path, cluster x offsets, and y rows."""
    u = 21.8
    gap = 2.2
    row_h = 13.2
    x_main = 30.0
    y_rows = [48.0, 66.5, 82.0, 97.5, 113.0, 128.5]

    rects: list[tuple[float, float, float, float]] = []
    polys: list[tuple[str, float]] = []

    def add_row(x_start: float, y: float, widths_u: list[float], height: float = row_h) -> None:
        cursor = x_start
        for w_u in widths_u:
            if w_u < 0:
                cursor += (-w_u) * u
                continue
            rects.append((cursor, y, w_u * u - gap, height))
            cursor += w_u * u

    # Row 0: Esc + F1..F12 (15u)
    add_row(x_main, y_rows[0], [1, -1, 1, 1, 1, 1, -0.5, 1, 1, 1, 1, -0.5, 1, 1, 1, 1])
    # Row 1: numbers + Backspace (15u)
    add_row(x_main, y_rows[1], [1] * 13 + [2.0])
    # Row 2 & 3 (ABNT2): Tab + 12 keys; Caps + 12 keys (incl. Ç) + L-shaped Enter
    add_row(x_main, y_rows[2], [1.5] + [1] * 12)
    add_row(x_main, y_rows[3], [1.75] + [1] * 12)

    ex0 = x_main + 13.5 * u
    ex1 = x_main + 15.0 * u - gap
    ex_step = x_main + 13.75 * u
    ey0 = y_rows[2]
    ey_mid = y_rows[2] + row_h
    ey1 = y_rows[3] + row_h
    enter_d = (
        f"M {ex0 + 2:.1f} {ey0:.1f} L {ex1 - 2:.1f} {ey0:.1f} "
        f"Q {ex1:.1f} {ey0:.1f}, {ex1:.1f} {ey0 + 2:.1f} "
        f"L {ex1:.1f} {ey1 - 2:.1f} Q {ex1:.1f} {ey1:.1f}, {ex1 - 2:.1f} {ey1:.1f} "
        f"L {ex_step + 2:.1f} {ey1:.1f} Q {ex_step:.1f} {ey1:.1f}, {ex_step:.1f} {ey1 - 2:.1f} "
        f"L {ex_step:.1f} {ey_mid:.1f} L {ex0 + 2:.1f} {ey_mid:.1f} "
        f"Q {ex0:.1f} {ey_mid:.1f}, {ex0:.1f} {ey_mid - 2:.1f} "
        f"L {ex0:.1f} {ey0 + 2:.1f} Q {ex0:.1f} {ey0:.1f}, {ex0 + 2:.1f} {ey0:.1f} Z"
    )
    polys.append((enter_d, (ex0 + ex1) * 0.5))

    # Row 4 (ABNT2): short LShift(1.25) + 12 keys + RShift(1.75) = 15u
    add_row(x_main, y_rows[4], [1.25] + [1] * 12 + [1.75])
    # Row 5: modifiers + Space(6.25u)
    add_row(x_main, y_rows[5], [1.25, 1.25, 1.25, 6.25, 1.25, 1.25, 1.25, 1.25])

    # Navigation + arrows cluster (3u)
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
    rects.append((x_num + 3 * u, y_rows[2], u - gap, (y_rows[3] - y_rows[2]) + row_h))
    rects.append((x_num + 3 * u, y_rows[4], u - gap, (y_rows[5] - y_rows[4]) + row_h))

    return rects, polys, x_nav, x_num, y_rows


def svg_g213(
    zone_colors: list[str] | None = None,
    led_on: bool = True,
    dark: bool = True,
    brightness: float = 1.0,
) -> str:
    """Return flat 2D technical top-down SVG silhouette of a Logitech G213 Prodigy keyboard."""
    zones = _normalize_zones(zone_colors)
    level = max(0.0, min(1.0, float(brightness)))
    active = bool(led_on) and level > 0.01

    body_fill = "#232327" if dark else "#EAEAEF"
    key_fill = "#1A1A1E" if dark else "#F4F4F7"
    palm_fill = "#1F1F23" if dark else "#E4E4EA"
    outline = "rgba(236,236,238,0.55)" if dark else "rgba(28,28,30,0.55)"
    detail = "rgba(236,236,238,0.30)" if dark else "rgba(28,28,30,0.30)"
    key_stroke = "rgba(236,236,238,0.34)" if dark else "rgba(28,28,30,0.32)"
    muted_led = "rgba(236,236,238,0.18)" if dark else "rgba(28,28,30,0.18)"

    rects, polys, x_nav, x_num, y_rows = _g213_key_layout()

    # Physical 5 RGB zone boundaries across the key deck
    z_bounds = [26.0, 126.0, 232.0, 362.0, 442.0, 534.0]

    def zone_for_x(cx: float) -> int:
        for i in range(5):
            if cx < z_bounds[i + 1]:
                return i
        return 4

    # Geometric Logitech G emblem above ESC (same authentic geometry as G102)
    g_arc = "M 39 24.7 A 7.8 7.8 0 1 0 39 40.3 L 39 36.8 A 4.3 4.3 0 1 1 39 28.2 Z"
    g_hook = "M 39.3 31.4 L 46.6 31.4 L 46.6 38.7 L 43.2 38.7 L 43.2 34.7 L 39.3 34.7 Z"

    if active:
        core_op = 0.22 + 0.78 * level
        glow_op = (0.38 if dark else 0.26) * level
        band_op = (0.28 if dark else 0.20) * level
        # Clip RGB underglow strictly to the actual key blocks (no muddy glow in blank spaces)
        defs = f"""
  <defs>
    <clipPath id="g213-blocks-clip">
      <rect x="28" y="46" width="24" height="17" rx="3"/>
      <rect x="71" y="46" width="90" height="17" rx="3"/>
      <rect x="169" y="46" width="90" height="17" rx="3"/>
      <rect x="267" y="46" width="90" height="17" rx="3"/>
      <rect x="28" y="64.5" width="329" height="79.5" rx="4"/>
      <rect x="{x_nav - 2:.1f}" y="46" width="67.5" height="17" rx="3"/>
      <rect x="{x_nav - 2:.1f}" y="64.5" width="67.5" height="33" rx="3"/>
      <rect x="{x_nav + 20:.1f}" y="111" width="23.5" height="18" rx="3"/>
      <rect x="{x_nav - 2:.1f}" y="126.5" width="67.5" height="17.5" rx="3"/>
      <rect x="{x_num - 2:.1f}" y="64.5" width="89.5" height="79.5" rx="4"/>
    </clipPath>
    <filter id="g213-zone-blur" x="-15%" y="-25%" width="130%" height="150%">
      <feGaussianBlur stdDeviation="5.5"/>
    </filter>
    <filter id="g213-g-glow" x="-60%" y="-60%" width="220%" height="220%">
      <feGaussianBlur stdDeviation="{1.6 + 1.2 * level:.2f}"/>
    </filter>
  </defs>"""
        bands = "\n".join(
            f'    <rect x="{z_bounds[i] - 5:.1f}" y="45" '
            f'width="{(z_bounds[i + 1] - z_bounds[i]) + 10:.1f}" height="101" '
            f'fill="{zones[i]}" opacity="{band_op:.3f}" filter="url(#g213-zone-blur)"/>'
            for i in range(5)
        )
        zone_glow = f'  <g clip-path="url(#g213-blocks-clip)">\n{bands}\n  </g>'
        g_logo = (
            f'  <g fill="{zones[0]}" opacity="{glow_op:.3f}" filter="url(#g213-g-glow)">\n'
            f'    <path d="{g_arc}"/><path d="{g_hook}"/>\n'
            f'  </g>\n'
            f'  <g fill="{zones[0]}" opacity="{core_op:.3f}">\n'
            f'    <path d="{g_arc}"/><path d="{g_hook}"/>\n'
            f'  </g>'
        )
    else:
        defs = ""
        zone_glow = ""
        g_logo = f'  <g fill="{muted_led}"><path d="{g_arc}"/><path d="{g_hook}"/></g>'

    keys_svg: list[str] = []
    for kx, ky, kw, kh in rects:
        cx = kx + kw * 0.5
        cy = ky + kh * 0.5
        zc = zones[zone_for_x(cx)]
        if active:
            bar_w = 13.0 if kw > 80 else (7.5 if kw > 26 else 5.2)
            keys_svg.append(
                f'  <rect x="{kx:.1f}" y="{ky:.1f}" width="{kw:.1f}" height="{kh:.1f}" rx="2.0" '
                f'fill="{key_fill}" stroke="{key_stroke}" stroke-width="0.75"/>'
                f'<line x1="{cx - bar_w * 0.5:.1f}" y1="{cy:.1f}" '
                f'x2="{cx + bar_w * 0.5:.1f}" y2="{cy:.1f}" '
                f'stroke="{zc}" stroke-width="1.35" stroke-linecap="round" opacity="{core_op * 0.90:.3f}"/>'
            )
        else:
            keys_svg.append(
                f'  <rect x="{kx:.1f}" y="{ky:.1f}" width="{kw:.1f}" height="{kh:.1f}" rx="2.0" '
                f'fill="{key_fill}" stroke="{key_stroke}" stroke-width="0.75"/>'
            )

    for pd, pcx in polys:
        zc = zones[zone_for_x(pcx)]
        keys_svg.append(
            f'  <path d="{pd}" fill="{key_fill}" stroke="{key_stroke}" stroke-width="0.75" stroke-linejoin="round"/>'
        )
        if active:
            keys_svg.append(
                f'  <line x1="{pcx - 4.5:.1f}" y1="{y_rows[2] + 6.6:.1f}" '
                f'x2="{pcx + 4.5:.1f}" y2="{y_rows[2] + 6.6:.1f}" '
                f'stroke="{zc}" stroke-width="1.35" stroke-linecap="round" opacity="{core_op * 0.90:.3f}"/>'
            )

    # 4 indicator LEDs above F9..F12 (Num, Caps, Scroll, Game Mode)
    lock_leds = "\n".join(
        f'  <circle cx="{lx:.1f}" cy="32.5" r="1.45" fill="{outline if i == 0 else muted_led}"/>'
        for i, lx in enumerate((276.0, 297.0, 318.0, 339.0))
    )

    # 2 round utility buttons above Print & Pause: Game Mode + Brightness
    util_btns = (
        f'  <circle cx="{x_nav + 9.5:.1f}" cy="32.5" r="5.5" fill="{key_fill}" stroke="{outline}" stroke-width="1.0"/>\n'
        f'  <circle cx="{x_nav + 53.5:.1f}" cy="32.5" r="5.5" fill="{key_fill}" stroke="{outline}" stroke-width="1.0"/>'
    )

    # Dedicated media controls above Numpad matching real G213 layout:
    # Top row: Mute round button + Volume pill (- / +)
    # Second row (aligned with F-row): 4 round buttons (Play/Pause, Stop, Prev, Next)
    media_top = (
        f'  <circle cx="{x_num + 9.5:.1f}" cy="32.5" r="5.5" fill="{key_fill}" stroke="{outline}" stroke-width="1.0"/>\n'
        f'  <rect x="{x_num + 28.0:.1f}" y="27.4" width="54.0" height="10.2" rx="5.1" '
        f'fill="{key_fill}" stroke="{outline}" stroke-width="1.0"/>\n'
        f'  <line x1="{x_num + 35.0:.1f}" y1="32.5" x2="{x_num + 40.5:.1f}" y2="32.5" stroke="{detail}" stroke-width="1.1" stroke-linecap="round"/>\n'
        f'  <line x1="{x_num + 69.5:.1f}" y1="32.5" x2="{x_num + 75.0:.1f}" y2="32.5" stroke="{detail}" stroke-width="1.1" stroke-linecap="round"/>\n'
        f'  <line x1="{x_num + 72.25:.1f}" y1="29.75" x2="{x_num + 72.25:.1f}" y2="35.25" stroke="{detail}" stroke-width="1.1" stroke-linecap="round"/>'
    )
    media_row = "\n".join(
        f'  <circle cx="{x_num + 9.5 + i * 21.8:.1f}" cy="{y_rows[0] + 6.6:.1f}" r="6.3" '
        f'fill="{key_fill}" stroke="{key_stroke}" stroke-width="0.9"/>'
        for i in range(4)
    )
    media_dots = ""
    if active:
        zc5 = zones[4]
        media_dots = "\n".join(
            f'  <circle cx="{x_num + 9.5 + i * 21.8:.1f}" cy="{y_rows[0] + 6.6:.1f}" r="1.5" '
            f'fill="{zc5}" opacity="{core_op * 0.88:.3f}"/>'
            for i in range(4)
        )

    # Cable with 3-rib strain relief exiting above Scroll Lock
    cx_cable = x_nav + 31.5
    cable = f"""  <!-- Cable and 3-rib strain relief above Scroll Lock -->
  <line x1="{cx_cable:.1f}" y1="1" x2="{cx_cable:.1f}" y2="7" stroke="{outline}" stroke-width="2.2" stroke-linecap="round"/>
  <rect x="{cx_cable - 2:.1f}" y="7" width="4" height="12" fill="{body_fill}" stroke="{outline}" stroke-width="1.2"/>
  <rect x="{cx_cable - 5.5:.1f}" y="7.8" width="11" height="2.8" rx="1.1" fill="{body_fill}" stroke="{outline}" stroke-width="1.15"/>
  <rect x="{cx_cable - 5.5:.1f}" y="11.8" width="11" height="2.8" rx="1.1" fill="{body_fill}" stroke="{outline}" stroke-width="1.15"/>
  <rect x="{cx_cable - 5.5:.1f}" y="15.8" width="11" height="2.8" rx="1.1" fill="{body_fill}" stroke="{outline}" stroke-width="1.15"/>"""

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 206">{defs}
{cable}

  <!-- Flat 2D outer chassis + integrated palm rest -->
  <path d="M 22 19 L 538 19 Q 545 19, 545 26 L 545 149 L 15 149 L 15 26 Q 15 19, 22 19 Z"
        fill="{body_fill}" stroke="{outline}" stroke-width="1.75" stroke-linejoin="round"/>
  <path d="M 15 149 L 545 149 L 545 186 Q 545 195, 536 195 L 24 195 Q 15 195, 15 186 Z"
        fill="{palm_fill}" stroke="{outline}" stroke-width="1.75" stroke-linejoin="round"/>
  <line x1="16" y1="149" x2="544" y2="149" stroke="{detail}" stroke-width="1.2"/>

  <!-- Top-left Logitech G emblem -->
{g_logo}

  <!-- Lock LEDs, utility & dedicated media buttons -->
{lock_leds}
{util_btns}
{media_top}
{media_row}
{media_dots}

  <!-- 5-zone backlit RGB underglow clipped to key clusters -->
{zone_glow}

  <!-- Full-size ABNT2 keycap grid -->
{chr(10).join(keys_svg)}
</svg>
"""


def svg_c525(active: bool = True, dark: bool = True) -> str:
    """Return flat 2D technical front-facing SVG silhouette of a Logitech C525 Fold-and-Go webcam."""
    body_fill = "#232327" if dark else "#EAEAEF"
    inner_fill = "#19191D" if dark else "#E1E1E7"
    clip_fill = "#1D1D21" if dark else "#E4E4EA"
    outline = "rgba(236,236,238,0.55)" if dark else "rgba(28,28,30,0.55)"
    detail = "rgba(236,236,238,0.34)" if dark else "rgba(28,28,30,0.34)"
    muted_led = "rgba(236,236,238,0.18)" if dark else "rgba(28,28,30,0.18)"
    # Real Logitech C525 features a curved vertical amber activity LED left of the lens
    led_color = "#F59E0B" if active else muted_led

    head_path = (
        "M 66 24 "
        "C 96 18, 164 18, 194 24 "
        "Q 214 28, 216 52 "
        "L 216 80 "
        "Q 214 104, 194 108 "
        "C 164 114, 96 114, 66 108 "
        "Q 46 104, 44 80 "
        "L 44 52 "
        "Q 46 28, 66 24 Z"
    )
    led_arc = "M 74.5 50.5 Q 71.2 64.5, 74.5 78.5"

    if active:
        defs = f"""
  <defs>
    <clipPath id="c525-head-clip">
      <path d="{head_path}"/>
    </clipPath>
    <filter id="c525-led-glow" x="-120%" y="-40%" width="340%" height="180%">
      <feGaussianBlur stdDeviation="3.0"/>
    </filter>
  </defs>"""
        led_layer = f"""  <g clip-path="url(#c525-head-clip)">
    <path d="{led_arc}" fill="none" stroke="{led_color}" stroke-width="7.0"
          stroke-linecap="round" opacity="0.38" filter="url(#c525-led-glow)"/>
    <path d="{led_arc}" fill="none" stroke="{led_color}" stroke-width="2.8"
          stroke-linecap="round"/>
  </g>"""
    else:
        defs = ""
        led_layer = (
            f'  <path d="{led_arc}" fill="none" stroke="{muted_led}" '
            f'stroke-width="2.6" stroke-linecap="round"/>'
        )

    # 5-dot staggered microphone grille right of the circular lens bezel
    mic_pts = [(162, 57), (162, 64), (162, 71), (167.5, 60.5), (167.5, 67.5)]
    mic_dots = "\n".join(
        f'  <circle cx="{mx}" cy="{my}" r="1.25" fill="{outline}"/>'
        for mx, my in mic_pts
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 260 182">{defs}
  <!-- Symmetrical fold-and-go monitor clip base -->
  <path d="M 74 128 L 186 128 Q 192 128, 191 135 L 188 156 Q 186 164, 175 164 L 85 164 Q 74 164, 72 156 L 69 135 Q 68 128, 74 128 Z"
        fill="{clip_fill}" stroke="{outline}" stroke-width="1.6" stroke-linejoin="round"/>
  <!-- Upper fold arm -->
  <path d="M 80 115 L 180 115 Q 191 115, 192 122 L 192 126 Q 190 130, 181 130 L 79 130 Q 70 130, 68 126 L 68 122 Q 69 115, 80 115 Z"
        fill="{body_fill}" stroke="{outline}" stroke-width="1.5" stroke-linejoin="round"/>
  <!-- Swivel hinge stem -->
  <rect x="115" y="108" width="30" height="12" rx="3" fill="{clip_fill}" stroke="{outline}" stroke-width="1.4"/>

  <!-- Pillowy rounded C525 camera head -->
  <path d="{head_path}" fill="{body_fill}"/>
{led_layer}
  <path d="{head_path}" fill="none" stroke="{outline}" stroke-width="1.9" stroke-linejoin="round"/>

  <!-- Characteristic lower horizontal crease across front faceplate -->
  <path d="M 48 92 C 90 97, 170 97, 212 92" fill="none" stroke="{detail}" stroke-width="1.25" stroke-linecap="round"/>

  <!-- Circular lens housing (slightly left of center like real C525) -->
  <circle cx="118" cy="64" r="30.5" fill="{inner_fill}" stroke="{outline}" stroke-width="1.6"/>
  <circle cx="118" cy="64" r="25.5" fill="none" stroke="{detail}" stroke-width="1.0"/>

  <!-- Iconic C525 horizontal widescreen lens window -->
  <path d="M 98 51 C 106 48.5, 130 48.5, 138 51 C 142 58, 142 70, 138 77 C 130 79.5, 106 79.5, 98 77 C 94 70, 94 58, 98 51 Z"
        fill="{body_fill}" stroke="{outline}" stroke-width="1.35" stroke-linejoin="round"/>

  <!-- Inner optical lens rings -->
  <circle cx="118" cy="64" r="11.5" fill="{inner_fill}" stroke="{outline}" stroke-width="1.3"/>
  <circle cx="118" cy="64" r="6.2" fill="none" stroke="{detail}" stroke-width="1.15"/>
  <circle cx="115.2" cy="61.2" r="1.8" fill="{outline}" opacity="0.65"/>

  <!-- 5-hole staggered microphone grille -->
{mic_dots}

  <!-- Subtle technical brand bar -->
  <line x1="178" y1="64" x2="198" y2="64" stroke="{detail}" stroke-width="1.8" stroke-linecap="round"/>
</svg>
"""


def svg_mini_icon(kind: str, dark: bool = True, active: bool = False) -> str:
    """Return an ultra-clean 28x28 silhouette icon for sidebar device rows."""
    if dark:
        stroke = "#ECECEE" if active else "#9E9EA6"
        fill = "rgba(34,184,255,0.16)" if active else "rgba(236,236,238,0.06)"
    else:
        stroke = "#1C1C1E" if active else "#686870"
        fill = "rgba(2,132,199,0.14)" if active else "rgba(28,28,30,0.05)"

    accent = (_ACCENT_DARK if dark else _ACCENT_LIGHT) if active else stroke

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


def svg_brand_mark(dark: bool = True) -> str:
    """Return crisp 512x512 Dock Modular + Dial brand mark SVG for the HeaderBar."""
    dial = _ACCENT_DARK if dark else _ACCENT_LIGHT
    if dark:
        defs = (
            '<defs><linearGradient id="brand-bg" x1="0" y1="0" x2="0" y2="1">'
            '<stop offset="0" stop-color="#2A2A2D"/>'
            '<stop offset="1" stop-color="#161618"/>'
            "</linearGradient></defs>\n"
        )
        bg_fill = "url(#brand-bg)"
    else:
        defs = ""
        bg_fill = "#1C1C1F"

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 512 512">\n'
        f"{defs}"
        f'<rect x="24" y="24" width="464" height="464" rx="100" fill="{bg_fill}"/>\n'
        f'<g transform="translate(256 256) scale(0.8) translate(-256 -256)">\n'
        f'  <rect x="96" y="108" width="248" height="196" rx="34"\n'
        f'        fill="#F7F7F8" fill-opacity="0.10" stroke="#F7F7F8" stroke-width="28" stroke-linejoin="round"/>\n'
        f'  <circle cx="164" cy="206" r="18" fill="#F7F7F8"/>\n'
        f'  <circle cx="220" cy="206" r="18" fill="#F7F7F8" fill-opacity="0.55"/>\n'
        f'  <circle cx="276" cy="206" r="18" fill="#F7F7F8" fill-opacity="0.55"/>\n'
        f'  <line x1="112" y1="364" x2="256" y2="364" stroke="#F7F7F8" stroke-width="28" stroke-linecap="round"/>\n'
        f'  <circle cx="348" cy="348" r="64" fill="#1E1E21" stroke="{dial}" stroke-width="28"/>\n'
        f'  <circle cx="348" cy="348" r="18" fill="{dial}"/>\n'
        f"</g>\n"
        f"</svg>\n"
    )
