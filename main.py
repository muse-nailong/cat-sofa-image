#!/usr/bin/env python3
"""A cat who definitely did not touch the sofa. No text anywhere.

Pure standard library: the scene is rasterised by hand into an RGB buffer
and written out as a PNG with zlib + struct.
"""
import math
import os
import struct
import zlib

SIZE = 1024
assert SIZE <= 1024

W = H = SIZE
buf = bytearray(W * H * 3)


def span(y, x1, x2, color):
    if y < 0 or y >= H:
        return
    x1 = max(0, int(x1)); x2 = min(W - 1, int(x2))
    if x2 < x1:
        return
    i = (y * W + x1) * 3
    n = x2 - x1 + 1
    buf[i:i + n * 3] = bytes(color) * n


def rect(x1, y1, x2, y2, color):
    for y in range(int(y1), int(y2) + 1):
        span(y, x1, x2, color)


def ellipse(cx, cy, rx, ry, color):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(y, cx - dx, cx + dx, color)


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def rrect(x1, y1, x2, y2, r, color):
    rect(x1 + r, y1, x2 - r, y2, color)
    rect(x1, y1 + r, x2, y2 - r, color)
    for cx, cy in ((x1 + r, y1 + r), (x2 - r, y1 + r),
                   (x1 + r, y2 - r), (x2 - r, y2 - r)):
        circle(cx, cy, r, color)


def polygon(points, color):
    ys = [p[1] for p in points]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for i in range(len(points)):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % len(points)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, xs[i], xs[i + 1], color)


def thick_line(p1, p2, width, color):
    dist = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
    steps = max(1, int(dist / max(2, width / 3)))
    for i in range(steps + 1):
        t = i / steps
        circle(p1[0] + (p2[0] - p1[0]) * t,
               p1[1] + (p2[1] - p1[1]) * t, width / 2, color)


def polyline(points, width, color):
    for a, b in zip(points, points[1:]):
        thick_line(a, b, width, color)


def bezier(p0, p1, p2, n=28):
    pts = []
    for i in range(n + 1):
        t = i / n
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        pts.append((x, y))
    return pts


def arc(cx, cy, rx, ry, a1, a2, width, color, n=36):
    pts = [(cx + rx * math.cos(a1 + (a2 - a1) * i / n),
            cy + ry * math.sin(a1 + (a2 - a1) * i / n)) for i in range(n + 1)]
    polyline(pts, width, color)


# ---- palette -------------------------------------------------------------
INK = (52, 38, 40)
SOFA = (66, 138, 132)
SOFA_DARK = (44, 104, 102)
SOFA_LIGHT = (96, 168, 158)
SOFA_PALE = (128, 192, 180)
CAT = (246, 164, 76)
CAT_DARK = (214, 118, 44)
CAT_LIGHT = (255, 196, 120)
CREAM = (255, 243, 220)
FLUFF = (255, 252, 244)
FLUFF_SHADE = (232, 222, 200)
PINK = (244, 130, 150)


def fluff(cx, cy, r):
    """A puff of sofa stuffing: overlapping soft blobs with shading."""
    for dx, dy, k in ((-0.55, 0.25, 0.62), (0.55, 0.25, 0.62),
                      (-0.3, -0.35, 0.7), (0.35, -0.3, 0.72),
                      (0, 0.45, 0.75), (0, -0.05, 0.85)):
        circle(cx + dx * r, cy + dy * r, r * k, FLUFF_SHADE)
    for dx, dy, k in ((-0.55, 0.12, 0.58), (0.55, 0.12, 0.58),
                      (-0.3, -0.48, 0.66), (0.35, -0.43, 0.68),
                      (0, 0.3, 0.7), (0, -0.18, 0.8)):
        circle(cx + dx * r, cy + dy * r, r * k, FLUFF)


def claw_slashes(x, y, length, gap, angle, color=CREAM):
    """Four parallel claw gouges, dark-edged so they read as torn fabric."""
    dx, dy = math.cos(angle), math.sin(angle)
    px, py = -dy, dx
    for i in range(4):
        ox, oy = px * gap * (i - 1.5), py * gap * (i - 1.5)
        shrink = 1 - 0.16 * abs(i - 1.5)
        a = (x + ox, y + oy)
        b = (x + ox + dx * length * shrink, y + oy + dy * length * shrink)
        mid = ((a[0] + b[0]) / 2 + px * 14, (a[1] + b[1]) / 2 + py * 14)
        polyline([(p[0] + 3, p[1] + 4) for p in bezier(a, mid, b)],
                 12, SOFA_DARK)
        polyline(bezier(a, mid, b), 8, color)


# ---- background: cosy living room -----------------------------------------
for y in range(730):
    t = y / 730
    span(y, 0, W - 1, (int(252 - 26 * t), int(232 - 34 * t),
                       int(198 - 36 * t)))
for y in range(730, H):                      # wooden floor
    t = (y - 730) / (H - 730)
    span(y, 0, W - 1, (int(186 - 52 * t), int(128 - 40 * t),
                       int(82 - 28 * t)))
rect(0, 722, W - 1, 734, (214, 182, 148))    # skirting board
for y in (790, 862, 944):
    rect(0, y, W - 1, y + 5, (138, 90, 56))
for x in range(90, W, 210):
    rect(x, 735, x + 5, H - 1, (150, 100, 62))

# framed picture (sun over hills, no words)
rrect(112, 84, 428, 306, 14, (120, 78, 48))
rrect(132, 104, 408, 286, 8, (168, 214, 228))
circle(338, 158, 34, (252, 196, 80))
polygon([(132, 286), (132, 238), (226, 196), (316, 244), (408, 214),
         (408, 286)], (116, 178, 110))
polygon([(132, 286), (210, 238), (300, 262), (408, 240), (408, 286)],
         (88, 154, 96))
# wall clock
circle(884, 172, 76, (120, 78, 48))
circle(884, 172, 64, CREAM)
for a in range(0, 360, 30):
    r = math.radians(a)
    thick_line((884 + 50 * math.cos(r), 172 + 50 * math.sin(r)),
               (884 + 58 * math.cos(r), 172 + 58 * math.sin(r)), 6, INK)
thick_line((884, 172), (884, 128), 9, INK)
thick_line((884, 172), (918, 190), 9, INK)
circle(884, 172, 9, (214, 84, 74))

# rug
ellipse(470, 912, 448, 104, (196, 96, 78))
ellipse(470, 912, 408, 88, (216, 124, 96))
ellipse(470, 912, 340, 66, (228, 152, 116))

# ---- the sofa (the victim) -------------------------------------------------
ellipse(392, 852, 366, 46, (150, 84, 58))    # shadow
for x in (128, 622):                         # legs
    polygon([(x, 786), (x + 34, 786), (x + 26, 852), (x + 8, 852)],
            (96, 60, 38))
rrect(72, 352, 708, 668, 58, SOFA_DARK)      # backrest shell
rrect(88, 366, 692, 656, 50, SOFA)
rrect(126, 392, 376, 614, 38, SOFA_LIGHT)    # back cushions
rrect(398, 392, 648, 614, 38, SOFA_LIGHT)
rrect(142, 406, 360, 470, 30, SOFA_PALE)
rrect(414, 406, 632, 470, 30, SOFA_PALE)
for cx in (251, 523):                        # cushion buttons
    for cy in (500, 556):
        circle(cx, cy, 9, SOFA_DARK)
rrect(88, 604, 692, 796, 36, SOFA_DARK)      # seat base
rrect(140, 612, 382, 706, 30, SOFA_PALE)     # seat cushions
rrect(396, 612, 638, 706, 30, SOFA_PALE)
rrect(54, 512, 178, 804, 48, SOFA_DARK)      # arms
rrect(602, 512, 726, 804, 48, SOFA_DARK)
rrect(66, 524, 166, 792, 40, SOFA)
rrect(614, 524, 714, 792, 40, SOFA)
ellipse(116, 548, 46, 26, SOFA_LIGHT)        # arm-top highlights
ellipse(664, 548, 46, 26, SOFA_LIGHT)
# throw pillows
polygon([(168, 520), (292, 492), (322, 618), (196, 650)], (240, 178, 84))
polygon([(196, 528), (282, 508), (304, 606), (216, 630)], (250, 198, 110))
polygon([(300, 560), (408, 540), (428, 648), (320, 668)], (226, 110, 96))
polygon([(326, 570), (398, 556), (412, 634), (340, 650)], (240, 136, 118))

# ---- the damage: nobody knows how this happened ----------------------------
# claw gouges across the right back cushion, stuffing peeking out
claw_slashes(462, 458, 132, 30, math.radians(38))
fluff(548, 540, 30)
fluff(596, 584, 24)
# gouges down the left arm too (thorough work)
claw_slashes(96, 600, 78, 23, math.radians(72))
fluff(132, 700, 22)
# the big tear in the right arm, nearest the cat: dark hole, torn flaps,
# stuffing erupting out of it
polygon([(628, 584), (676, 560), (712, 604), (700, 664), (720, 716),
         (672, 756), (630, 724), (646, 668), (618, 628)], (30, 62, 62))
polygon([(628, 584), (676, 560), (664, 622), (632, 640)], SOFA_LIGHT)
polygon([(700, 664), (720, 716), (672, 756), (668, 690)], SOFA)
polygon([(630, 724), (672, 756), (640, 792), (612, 752)], SOFA_LIGHT)
fluff(672, 640, 42)
fluff(702, 700, 36)
fluff(650, 722, 32)
fluff(698, 608, 26)
# torn seat cushion
claw_slashes(458, 642, 96, 23, math.radians(18))
fluff(540, 682, 28)
# stuffing trail: from the sofa, across the rug, straight to the cat
for cx, cy, r in ((700, 812, 34), (646, 856, 26), (716, 884, 22),
                  (592, 902, 20), (668, 932, 26), (756, 922, 20),
                  (512, 862, 18), (428, 916, 22), (330, 884, 17),
                  (238, 926, 20), (560, 800, 16)):
    fluff(cx, cy, r)
# a few loose threads dangling from the tear
for x, y in ((646, 748), (684, 762), (712, 730)):
    pts = [(x + 7 * math.sin((yy - y) / 16), yy)
           for yy in range(y, y + 62, 8)]
    polyline(pts, 5, CREAM)

# ---- the cat: sitting beside it, licking a paw, looking elsewhere ---------
ellipse(838, 942, 158, 32, (150, 84, 58))    # shadow
# tail curling round the front, tip twitching up
tail = bezier((762, 864), (648, 972), (884, 966))
polyline(tail, 52, CAT_DARK)
polyline(tail, 42, CAT)
for p in tail[6::7]:
    thick_line((p[0] - 4, p[1] - 20), (p[0] + 6, p[1] + 20), 13, CAT_DARK)
circle(884, 966, 24, CAT)
# body
ellipse(838, 772, 126, 172, CAT_DARK)
ellipse(838, 762, 118, 164, CAT)
ellipse(736, 872, 58, 74, CAT)               # haunches
ellipse(940, 872, 58, 74, CAT)
ellipse(838, 812, 70, 112, CREAM)            # belly
for side in (-1, 1):                         # flank stripes
    for cy in (716, 772):
        thick_line((838 + side * 112, cy), (838 + side * 82, cy + 18),
                   12, CAT_DARK)
# planted front leg
thick_line((788, 806), (784, 912), 56, CAT)
ellipse(784, 928, 46, 26, CREAM)
for dx in (-18, 0, 18):
    thick_line((784 + dx, 912), (784 + dx, 934), 6, CAT_DARK)
# raised leg, paw up by the mouth for a casual lick
polyline([(892, 736), (950, 800), (928, 656)], 56, CAT_DARK)
polyline([(892, 736), (950, 800), (928, 656)], 46, CAT)
ellipse(926, 640, 40, 46, CREAM)             # the paw itself
for dx in (-16, 0, 16):
    thick_line((926 + dx, 606), (926 + dx, 630), 6, CAT_DARK)
# ears
polygon([(742, 492), (758, 372), (842, 452)], CAT_DARK)
polygon([(934, 492), (918, 372), (834, 452)], CAT_DARK)
polygon([(762, 470), (772, 402), (820, 450)], PINK)
polygon([(914, 470), (904, 402), (856, 450)], PINK)
# head
circle(838, 552, 124, CAT_DARK)
circle(838, 544, 118, CAT)
ellipse(838, 612, 66, 44, CREAM)             # muzzle
for dx in (-34, 0, 34):                      # forehead stripes
    thick_line((838 + dx, 442), (838 + dx, 478), 13, CAT_DARK)
for side in (-1, 1):                         # cheek stripes
    thick_line((838 + side * 104, 566), (838 + side * 76, 578), 11, CAT_DARK)
    thick_line((838 + side * 100, 606), (838 + side * 74, 610), 11, CAT_DARK)
# eyes: wide, innocent, aimed firmly away from the sofa (up and to the right)
for cx in (786, 890):
    ellipse(cx, 538, 32, 38, (255, 255, 255))
    circle(cx + 17, 526, 16, INK)
    circle(cx + 22, 519, 6, (255, 255, 255))
    arc(cx, 492, 34, 20, math.pi * 1.12, math.pi * 1.88, 9, CAT_DARK)
# nose, mouth, and the tongue mid-lick toward the raised paw
polygon([(822, 590), (854, 590), (838, 608)], (232, 96, 116))
arc(838, 608, 24, 16, 0.25, math.pi - 0.6, 7, INK)
ellipse(892, 622, 34, 15, PINK)              # tongue reaching the paw
ellipse(884, 616, 20, 8, (252, 168, 182))
# whiskers
for side in (-1, 1):
    for dy, tilt in ((-12, -16), (2, 0), (16, 16)):
        thick_line((838 + side * 52, 602 + dy),
                   (838 + side * 138, 602 + dy + tilt), 5, (255, 255, 255))
# red collar with a bell
arc(838, 648, 88, 44, 0.35, math.pi - 0.35, 20, (214, 74, 74))
circle(838, 700, 20, (250, 196, 80))
circle(831, 693, 6, (255, 230, 160))
thick_line((824, 706), (852, 706), 5, (196, 140, 44))
# a halo, because this cat is an angel who was never near that sofa
arc(838, 352, 76, 22, 0, 2 * math.pi, 13, (250, 206, 92))
arc(838, 352, 76, 22, math.pi * 1.05, math.pi * 1.7, 13, (255, 232, 150))

# ---- the evidence the licking hasn't removed yet ---------------------------
fluff(926, 668, 30)                          # stuffing stuck to the raised paw
fluff(958, 622, 20)
pts = [(940 + 6 * math.sin((yy - 680) / 14), yy)
       for yy in range(684, 756, 8)]         # a dangling strand of it
polyline(pts, 9, FLUFF)
fluff(940, 768, 18)
fluff(782, 448, 20)                          # a tuft on one ear
fluff(724, 596, 16)                          # and on a whisker
fluff(784, 936, 18)                          # and under the planted paw


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += buf[y * W * 3:(y + 1) * W * 3]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    assert len(png) < 1024 * 1024, len(png)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    print(path, len(png))


if __name__ == "__main__":
    write_png("/output/entry.png")
