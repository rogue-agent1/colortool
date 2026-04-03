#!/usr/bin/env python3
"""colortool - Color converter and inspector.

Convert between hex, RGB, HSL, HSV, CMYK. Preview colors in terminal.
Generate palettes, find contrast ratios, and name colors.

Usage:
    colortool "#FF6B35"              # inspect color
    colortool "rgb(255,107,53)"      # from RGB
    colortool "hsl(20,100%,60%)"     # from HSL
    colortool coral                   # named color
    colortool contrast "#000" "#FFF"  # WCAG contrast ratio
    colortool palette "#FF6B35"       # generate palette
    colortool blend "#FF0000" "#0000FF" --steps 5  # gradient
"""
import argparse
import colorsys
import math
import re
import sys

# CSS named colors (subset of most common)
NAMED = {
    "black": (0,0,0), "white": (255,255,255), "red": (255,0,0), "green": (0,128,0),
    "blue": (0,0,255), "yellow": (255,255,0), "cyan": (0,255,255), "magenta": (255,0,255),
    "orange": (255,165,0), "purple": (128,0,128), "pink": (255,192,203),
    "coral": (255,127,80), "salmon": (250,128,114), "tomato": (255,99,71),
    "gold": (255,215,0), "khaki": (240,230,140), "lime": (0,255,0),
    "teal": (0,128,128), "navy": (0,0,128), "indigo": (75,0,130),
    "violet": (238,130,238), "turquoise": (64,224,208), "olive": (128,128,0),
    "maroon": (128,0,0), "aqua": (0,255,255), "silver": (192,192,192),
    "gray": (128,128,128), "grey": (128,128,128), "chocolate": (210,105,30),
    "crimson": (220,20,60), "firebrick": (178,34,34), "forestgreen": (34,139,34),
    "royalblue": (65,105,225), "slateblue": (106,90,205), "steelblue": (70,130,180),
    "skyblue": (135,206,235), "hotpink": (255,105,180), "deeppink": (255,20,147),
    "orchid": (218,112,214), "plum": (221,160,221), "sienna": (160,82,45),
    "peru": (205,133,63), "tan": (210,180,140), "wheat": (245,222,179),
    "lavender": (230,230,250), "beige": (245,245,220), "ivory": (255,255,240),
    "mintcream": (245,255,250), "honeydew": (240,255,240), "snow": (255,250,250),
}


def parse_color(s: str) -> tuple[int, int, int]:
    """Parse color string to RGB tuple."""
    s = s.strip().lower()

    # Named color
    if s in NAMED:
        return NAMED[s]

    # Hex: #RGB, #RRGGBB
    m = re.match(r'^#?([0-9a-f]{3}|[0-9a-f]{6})$', s)
    if m:
        h = m.group(1)
        if len(h) == 3:
            h = h[0]*2 + h[1]*2 + h[2]*2
        return (int(h[0:2],16), int(h[2:4],16), int(h[4:6],16))

    # rgb(r,g,b)
    m = re.match(r'rgb\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\)', s)
    if m:
        return (int(m.group(1)), int(m.group(2)), int(m.group(3)))

    # hsl(h,s%,l%)
    m = re.match(r'hsl\(\s*(\d+)\s*,\s*(\d+)%?\s*,\s*(\d+)%?\s*\)', s)
    if m:
        h, sat, l = int(m.group(1)), int(m.group(2)), int(m.group(3))
        r, g, b = colorsys.hls_to_rgb(h/360, l/100, sat/100)
        return (round(r*255), round(g*255), round(b*255))

    raise ValueError(f"Cannot parse color: {s}")


def rgb_to_hex(r, g, b) -> str:
    return f"#{r:02X}{g:02X}{b:02X}"


def rgb_to_hsl(r, g, b) -> tuple[int, int, int]:
    h, l, s = colorsys.rgb_to_hls(r/255, g/255, b/255)
    return (round(h*360), round(s*100), round(l*100))


def rgb_to_hsv(r, g, b) -> tuple[int, int, int]:
    h, s, v = colorsys.rgb_to_hsv(r/255, g/255, b/255)
    return (round(h*360), round(s*100), round(v*100))


def rgb_to_cmyk(r, g, b) -> tuple[int, int, int, int]:
    if r == g == b == 0:
        return (0, 0, 0, 100)
    c = 1 - r/255
    m = 1 - g/255
    y = 1 - b/255
    k = min(c, m, y)
    return (round((c-k)/(1-k)*100), round((m-k)/(1-k)*100),
            round((y-k)/(1-k)*100), round(k*100))


def luminance(r, g, b) -> float:
    """Relative luminance per WCAG 2.0."""
    def lin(v):
        v = v / 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast_ratio(rgb1, rgb2) -> float:
    l1 = luminance(*rgb1)
    l2 = luminance(*rgb2)
    lighter = max(l1, l2)
    darker = min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)


def ansi_swatch(r, g, b, width=6) -> str:
    """Terminal color swatch using 24-bit ANSI."""
    return f"\033[48;2;{r};{g};{b}m{' ' * width}\033[0m"


def find_nearest_name(r, g, b) -> str:
    """Find closest named color."""
    best_name = "unknown"
    best_dist = float("inf")
    for name, (nr, ng, nb) in NAMED.items():
        d = math.sqrt((r-nr)**2 + (g-ng)**2 + (b-nb)**2)
        if d < best_dist:
            best_dist = d
            best_name = name
    return best_name


def cmd_info(args):
    """Inspect a color."""
    r, g, b = parse_color(args.color)
    h, s, l = rgb_to_hsl(r, g, b)
    hv, sv, v = rgb_to_hsv(r, g, b)
    c, m, y, k = rgb_to_cmyk(r, g, b)
    name = find_nearest_name(r, g, b)

    print(f"  {ansi_swatch(r, g, b, 12)}  {rgb_to_hex(r, g, b)}")
    print()
    print(f"  Hex:     {rgb_to_hex(r, g, b)}")
    print(f"  RGB:     rgb({r}, {g}, {b})")
    print(f"  HSL:     hsl({h}, {s}%, {l}%)")
    print(f"  HSV:     hsv({hv}, {sv}%, {v}%)")
    print(f"  CMYK:    cmyk({c}%, {m}%, {y}%, {k}%)")
    print(f"  Nearest: {name}")
    print(f"  Lum:     {luminance(r, g, b):.4f}")

    # WCAG contrast with black/white
    cb = contrast_ratio((r,g,b), (0,0,0))
    cw = contrast_ratio((r,g,b), (255,255,255))
    print(f"  vs Black: {cb:.2f}:1 {'✅' if cb >= 4.5 else '❌'} (AA text)")
    print(f"  vs White: {cw:.2f}:1 {'✅' if cw >= 4.5 else '❌'} (AA text)")


def cmd_contrast(args):
    """WCAG contrast ratio between two colors."""
    rgb1 = parse_color(args.color1)
    rgb2 = parse_color(args.color2)
    ratio = contrast_ratio(rgb1, rgb2)

    print(f"  {ansi_swatch(*rgb1, 4)} {rgb_to_hex(*rgb1)}  vs  {ansi_swatch(*rgb2, 4)} {rgb_to_hex(*rgb2)}")
    print(f"  Ratio: {ratio:.2f}:1")
    print(f"  AA Normal (4.5:1):  {'✅ Pass' if ratio >= 4.5 else '❌ Fail'}")
    print(f"  AA Large (3.0:1):   {'✅ Pass' if ratio >= 3.0 else '❌ Fail'}")
    print(f"  AAA Normal (7.0:1): {'✅ Pass' if ratio >= 7.0 else '❌ Fail'}")
    print(f"  AAA Large (4.5:1):  {'✅ Pass' if ratio >= 4.5 else '❌ Fail'}")


def cmd_palette(args):
    """Generate color palette."""
    r, g, b = parse_color(args.color)
    h, s, l = rgb_to_hsl(r, g, b)

    print(f"  Base: {ansi_swatch(r, g, b)} {rgb_to_hex(r, g, b)}")
    print()

    # Complementary
    ch = (h + 180) % 360
    cr, cg, cb = [round(x*255) for x in colorsys.hls_to_rgb(ch/360, l/100, s/100)]
    print(f"  Complementary: {ansi_swatch(cr, cg, cb)} {rgb_to_hex(cr, cg, cb)}")

    # Triadic
    print(f"  Triadic:")
    for offset in [120, 240]:
        th = (h + offset) % 360
        tr, tg, tb = [round(x*255) for x in colorsys.hls_to_rgb(th/360, l/100, s/100)]
        print(f"    {ansi_swatch(tr, tg, tb)} {rgb_to_hex(tr, tg, tb)}")

    # Shades (lighter/darker)
    print(f"  Shades:")
    for factor in [0.2, 0.4, 0.6, 0.8, 1.0]:
        sr, sg, sb = round(r*factor), round(g*factor), round(b*factor)
        print(f"    {ansi_swatch(sr, sg, sb)} {rgb_to_hex(sr, sg, sb)}")


def cmd_blend(args):
    """Blend between two colors."""
    rgb1 = parse_color(args.color1)
    rgb2 = parse_color(args.color2)
    steps = args.steps

    print(f"  {rgb_to_hex(*rgb1)} → {rgb_to_hex(*rgb2)} ({steps} steps)")
    for i in range(steps):
        t = i / (steps - 1) if steps > 1 else 0
        r = round(rgb1[0] + (rgb2[0] - rgb1[0]) * t)
        g = round(rgb1[1] + (rgb2[1] - rgb1[1]) * t)
        b = round(rgb1[2] + (rgb2[2] - rgb1[2]) * t)
        print(f"    {ansi_swatch(r, g, b)} {rgb_to_hex(r, g, b)}")


def main():
    parser = argparse.ArgumentParser(description="Color converter and inspector")
    sub = parser.add_subparsers(dest="command")

    p = sub.add_parser("info", help="Inspect a color")
    p.add_argument("color")

    p = sub.add_parser("contrast", help="WCAG contrast ratio")
    p.add_argument("color1")
    p.add_argument("color2")

    p = sub.add_parser("palette", help="Generate palette")
    p.add_argument("color")

    p = sub.add_parser("blend", help="Blend between colors")
    p.add_argument("color1")
    p.add_argument("color2")
    p.add_argument("--steps", type=int, default=5)

    args = parser.parse_args()

    if args.command == "contrast":
        cmd_contrast(args)
    elif args.command == "palette":
        cmd_palette(args)
    elif args.command == "blend":
        cmd_blend(args)
    elif args.command == "info":
        cmd_info(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
