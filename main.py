#!/usr/bin/env python3
"""Draw the Cutest Puppy — one code-drawn image to /output/entry.png.

Python 3.13 stdlib only (math, struct, sys, zlib). No network, no random,
no timestamps: the same source always writes the same bytes.

Concept: "Milo" — a golden puppy sitting front-on, head tilted, floppy
caramel ears, oversized glossy eyes, pink tongue peeking out, a little red
bow on one ear and toe-bean paws. Soft cream background, warm glow behind
him. Cuteness shown, not explained: no text anywhere in the image.

Rasterizer: analytic anti-aliased shapes (circle / ellipse / rounded-rect
signed-distance coverage, small polygons supersampled) composited over a
per-pixel gradient + radial-glow background, then PNG-encoded by hand.
"""
import math
import struct
import sys
import zlib

W = 1024
H = 1024

# ---------------------------------------------------------------- palette
CREAM_TOP = (255, 243, 223)
CREAM_BOT = (255, 226, 186)
GLOW = (255, 205, 140)
GOLD = (247, 200, 115)        # main fur
GOLD_DARK = (224, 160, 80)     # outline / shading fur
CARAMEL = (201, 138, 75)       # floppy ears
CARAMEL_DARK = (169, 107, 50)  # inner ear
CREAM_FUR = (255, 243, 220)    # chest / muzzle
DARK = (43, 26, 16)            # eyes / nose
PINK = (242, 139, 168)         # tongue
PINK_DARK = (226, 107, 140)
BLUSH = (245, 163, 163)
RED = (228, 87, 74)            # bow
RED_DARK = (198, 59, 54)
WHITE = (255, 255, 255)
SHADOW = (120, 70, 30)

# ---------------------------------------------------------------- canvas
buf = bytearray(W * H * 3)


def _clamp01(v):
    return 0.0 if v < 0.0 else (1.0 if v > 1.0 else v)


def blend(px, py, color, alpha):
    """Blend color onto pixel (px, py) with coverage alpha 0..1."""
    if alpha <= 0.0 or px < 0 or py < 0 or px >= W or py >= H:
        return
    if alpha > 1.0:
        alpha = 1.0
    i = (py * W + px) * 3
    ia = 1.0 - alpha
    buf[i] = int(color[0] * alpha + buf[i] * ia + 0.5)
    buf[i + 1] = int(color[1] * alpha + buf[i + 1] * ia + 0.5)
    buf[i + 2] = int(color[2] * alpha + buf[i + 2] * ia + 0.5)


def paint_background():
    """Vertical cream gradient + warm radial glow + soft corner vignette."""
    for y in range(H):
        t = y / (H - 1)
        r0 = CREAM_TOP[0] + (CREAM_BOT[0] - CREAM_TOP[0]) * t
        g0 = CREAM_TOP[1] + (CREAM_BOT[1] - CREAM_TOP[1]) * t
        b0 = CREAM_TOP[2] + (CREAM_BOT[2] - CREAM_TOP[2]) * t
        row = y * W * 3
        dy = (y - 560) / 430.0
        dy2 = dy * dy
        for x in range(W):
            dx = (x - 512) / 430.0
            d2 = dx * dx + dy2
            glow = 0.0
            if d2 < 1.0:
                glow = (1.0 - d2) * 0.35
            # vignette: darken far corners slightly
            vx = (x - 512) / 512.0
            vy = (y - 512) / 512.0
            vig = 1.0 - 0.06 * max(0.0, vx * vx + vy * vy - 0.55)
            i = row + x * 3
            buf[i] = int((r0 + (GLOW[0] - r0) * glow) * vig + 0.5)
            buf[i + 1] = int((g0 + (GLOW[1] - g0) * glow) * vig + 0.5)
            buf[i + 2] = int((b0 + (GLOW[2] - b0) * glow) * vig + 0.5)


def ellipse(cx, cy, rx, ry, color, alpha=1.0, rot=0.0):
    """Filled ellipse with ~1px analytic anti-aliased edge."""
    if rx <= 0 or ry <= 0:
        return
    cosr = math.cos(rot)
    sinr = math.sin(rot)
    # axis-aligned bbox of the rotated ellipse
    ex = math.sqrt((rx * cosr) ** 2 + (ry * sinr) ** 2)
    ey = math.sqrt((rx * sinr) ** 2 + (ry * cosr) ** 2)
    x0 = max(0, int(cx - ex - 2))
    x1 = min(W - 1, int(cx + ex + 2))
    y0 = max(0, int(cy - ey - 2))
    y1 = min(H - 1, int(cy + ey + 2))
    k = min(rx, ry)  # edge width ~1px in normalised units
    for y in range(y0, y1 + 1):
        dy = y - cy
        for x in range(x0, x1 + 1):
            dx = x - cx
            # rotate point back by -rot
            u = (dx * cosr + dy * sinr) / rx
            v = (-dx * sinr + dy * cosr) / ry
            d = math.sqrt(u * u + v * v)
            cov = _clamp01((1.0 - d) * k + 0.5)
            if cov > 0.0:
                blend(x, y, color, alpha * cov)


def circle(cx, cy, r, color, alpha=1.0):
    ellipse(cx, cy, r, r, color, alpha)


def rounded_rect(x, y, w, h, r, color, alpha=1.0):
    """Filled rounded rectangle, SDF edge."""
    x0 = max(0, int(x - 2))
    x1 = min(W - 1, int(x + w + 2))
    y0 = max(0, int(y - 2))
    y1 = min(H - 1, int(y + h + 2))
    cx, cy = x + w / 2.0, y + h / 2.0
    hx, hy = w / 2.0 - r, h / 2.0 - r
    for yy in range(y0, y1 + 1):
        for xx in range(x0, x1 + 1):
            qx = abs(xx - cx) - hx
            qy = abs(yy - cy) - hy
            ox = qx if qx > 0 else 0.0
            oy = qy if qy > 0 else 0.0
            d = math.sqrt(ox * ox + oy * oy) + min(max(qx, qy), 0.0) - r
            cov = _clamp01(0.5 - d)
            if cov > 0.0:
                blend(xx, yy, color, alpha * cov)


def poly(points, color, alpha=1.0, ss=4):
    """Small polygon, supersampled inside its bbox (bow triangles etc.)."""
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    x0 = max(0, int(min(xs) - 2))
    x1 = min(W - 1, int(max(xs) + 2))
    y0 = max(0, int(min(ys) - 2))
    y1 = min(H - 1, int(max(ys) + 2))
    n = len(points)

    def inside(px, py):
        # even-odd ray cast
        c = False
        j = n - 1
        for i in range(n):
            xi, yi = points[i]
            xj, yj = points[j]
            if (yi > py) != (yj > py):
                if px < (xj - xi) * (py - yi) / (yj - yi) + xi:
                    c = not c
            j = i
        return c

    step = 1.0 / ss
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            hits = 0
            for sy in range(ss):
                for sx in range(ss):
                    if inside(x + (sx + 0.5) * step, y + (sy + 0.5) * step):
                        hits += 1
            if hits:
                blend(x, y, color, alpha * hits / (ss * ss))


def dots_chain(points, r, color, alpha=1.0):
    """A stroke made of overlapping small circles (mouth curves, toes)."""
    for (x, y) in points:
        circle(x, y, r, color, alpha)


def line_points(x0, y0, x1, y1, steps):
    return [(x0 + (x1 - x0) * i / steps, y0 + (y1 - y0) * i / steps)
            for i in range(steps + 1)]


def arc_points(cx, cy, rx, ry, a0, a1, steps):
    return [(cx + rx * math.cos(a0 + (a1 - a0) * i / steps),
             cy + ry * math.sin(a0 + (a1 - a0) * i / steps))
            for i in range(steps + 1)]


# ---------------------------------------------------------------- the puppy
def draw():
    paint_background()

    # pastel bokeh dots, kept to the edges so the puppy stays the subject
    for (x, y, r, c, a) in [
        (120, 180, 16, (244, 178, 178), 0.30), (880, 150, 12, (168, 205, 235), 0.28),
        (150, 760, 14, (178, 222, 190), 0.26), (905, 800, 18, (244, 178, 178), 0.26),
        (220, 110, 9, (255, 214, 140), 0.35), (800, 90, 10, (244, 178, 178), 0.30),
        (90, 480, 11, (168, 205, 235), 0.24), (940, 470, 9, (178, 222, 190), 0.26),
        (300, 930, 10, (244, 178, 178), 0.28), (730, 940, 12, (255, 214, 140), 0.30),
    ]:
        circle(x, y, r, c, a)

    # soft ground shadow
    ellipse(512, 908, 300, 42, SHADOW, 0.16)
    ellipse(512, 912, 210, 28, SHADOW, 0.14)

    # tail peeking out on the right, tucked behind the body's lower edge
    ellipse(740, 812, 68, 46, GOLD_DARK, 1.0, rot=0.5)
    ellipse(752, 802, 46, 30, GOLD, 1.0, rot=0.5)

    # sitting body
    ellipse(512, 762, 215, 172, GOLD)
    ellipse(512, 806, 118, 100, CREAM_FUR)          # chest patch
    ellipse(512, 882, 118, 52, GOLD_DARK, 0.28)     # belly shading

    # front paws with toe beans
    for cx in (430, 594):
        ellipse(cx, 880, 80, 56, GOLD)
        ellipse(cx, 884, 62, 40, CREAM_FUR, 0.9)
        # toe lines (short, subtle)
        for tx in (cx - 26, cx + 26):
            dots_chain(line_points(tx, 858, tx, 880, 5), 3.0, CARAMEL_DARK, 0.5)
        # pink toe-bean dots along the paw front
        for k, dx in enumerate((-30, 0, 30)):
            ellipse(cx + dx, 918, 9, 7, PINK, 0.85)

    # floppy ears (behind the head)
    ellipse(330, 468, 80, 152, CARAMEL, 1.0, rot=0.30)
    ellipse(694, 468, 80, 152, CARAMEL, 1.0, rot=-0.30)
    ellipse(344, 478, 48, 106, CARAMEL_DARK, 0.85, rot=0.30)
    ellipse(680, 478, 48, 106, CARAMEL_DARK, 0.85, rot=-0.30)
    ellipse(318, 452, 26, 84, GOLD_DARK, 0.35, rot=0.30)   # ear edge light
    ellipse(706, 452, 26, 84, GOLD_DARK, 0.35, rot=-0.30)

    # big round head (slight tilt feel: right ear sits lower, bow tilted)
    circle(512, 430, 215, GOLD)
    ellipse(512, 598, 150, 58, GOLD_DARK, 0.30)     # chin shading

    # forehead tuft
    ellipse(472, 232, 20, 26, GOLD, 1.0, rot=-0.35)
    ellipse(512, 220, 22, 30, GOLD, 1.0)
    ellipse(552, 232, 20, 26, GOLD, 1.0, rot=0.35)

    # little red bow on the right ear base
    poly([(640, 238), (700, 210), (700, 268)], RED)
    poly([(640, 238), (580, 210), (580, 268)], RED)
    poly([(640, 238), (700, 210), (700, 268)], RED_DARK, 0.25)
    circle(640, 238, 17, RED_DARK)
    circle(640, 238, 12, RED)
    ellipse(634, 232, 5, 3, WHITE, 0.7)
    # ribbon tails
    poly([(636, 254), (622, 292), (640, 288)], RED_DARK)
    poly([(646, 254), (664, 290), (648, 292)], RED_DARK)

    # muzzle: two cream cheeks + chin (kept small so it reads as a muzzle,
    # not a white bib)
    ellipse(470, 528, 52, 40, CREAM_FUR)
    ellipse(554, 528, 52, 40, CREAM_FUR)
    ellipse(512, 560, 44, 28, CREAM_FUR)

    # blush
    ellipse(348, 505, 34, 20, BLUSH, 0.45)
    ellipse(676, 505, 34, 20, BLUSH, 0.45)

    # eyes: oversized, glossy, with big highlights
    for ex in (420, 604):
        circle(ex, 400, 58, GOLD_DARK)              # soft outline ring
        circle(ex, 400, 54, DARK)
        circle(ex - 18, 380, 17, WHITE, 0.95)      # main sparkle
        circle(ex + 20, 420, 7, WHITE, 0.9)        # second sparkle
    # gentle raised brows
    ellipse(420, 322, 30, 8, GOLD_DARK, 0.55, rot=-0.12)
    ellipse(604, 322, 30, 8, GOLD_DARK, 0.55, rot=0.12)

    # nose with shine
    ellipse(512, 498, 38, 26, DARK)
    ellipse(500, 490, 10, 7, WHITE, 0.85)

    # mouth: philtrum + two curves, tongue peeking out (wide, rounded)
    dots_chain(line_points(512, 522, 512, 546, 6), 3.0, DARK, 0.9)
    dots_chain(arc_points(493, 536, 20, 14, 0.15 * math.pi, 0.85 * math.pi, 10),
               3.0, DARK, 0.9)
    dots_chain(arc_points(531, 536, 20, 14, 0.15 * math.pi, 0.85 * math.pi, 10),
               3.0, DARK, 0.9)
    rounded_rect(486, 546, 52, 58, 20, PINK)
    ellipse(512, 598, 22, 12, PINK)
    dots_chain(line_points(512, 556, 512, 588, 7), 2.0, PINK_DARK, 0.8)

    # whisker dots (two per side, faint)
    for (x, y) in [(432, 528), (428, 550), (592, 528), (596, 550)]:
        circle(x, y, 3.5, CARAMEL_DARK, 0.45)

    # tiny sparkles near the bow and the left ear
    for (x, y, r) in [(712, 190, 9), (330, 300, 8), (700, 330, 6)]:
        poly([(x, y - r), (x + r * 0.35, y - r * 0.35), (x + r, y),
              (x + r * 0.35, y + r * 0.35), (x, y + r), (x - r * 0.35, y + r * 0.35),
              (x - r, y), (x - r * 0.35, y - r * 0.35)], WHITE, 0.85, ss=3)


# ---------------------------------------------------------------- PNG encode
def write_png(path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)  # filter: none
        raw += buf[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)

    def chunk(typ, data):
        c = struct.pack(">I", len(data)) + typ + data
        return c + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", comp)
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    draw()
    n = write_png(out)
    print(f"wrote {out} ({W}x{H}, {n} bytes)")


if __name__ == "__main__":
    main()
