#!/usr/bin/env python3
"""Renderer for "Brewed to Perfection: A Sleepy Owl Barista's First Latte".

Editorial-cartoon look: bold ink outlines, flat warm colours, one clear
diagonal from the owl's half-shut eye down the milk stream into a very
crooked foam heart.

Draws at 4x supersample and downscales with LANCZOS, then writes
entry.png (1024x1024, deterministic) plus a gitignored preview_300.png.

Requires Pillow (development only -- the entry itself ships the PNG).

    python3 tools/render.py
"""

import math
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

# --------------------------------------------------------------------------
# canvas / scaling
# --------------------------------------------------------------------------

W = 1024          # final size
S = 4             # supersample factor
R = W * S         # render size

FONT_DIR = "/usr/share/fonts/truetype/sand-box/google"

# --------------------------------------------------------------------------
# palette -- flat, warm, morning cafe
# --------------------------------------------------------------------------

INK        = (46, 28, 22)
INK_SOFT   = (96, 62, 44)

WALL_TOP   = (255, 229, 183)
WALL_BOT   = (247, 203, 150)
GLOW       = (255, 243, 206)

COUNTER    = (198, 126, 66)
COUNTER_HI = (221, 156, 95)
COUNTER_LO = (165, 99, 50)

OWL_BODY   = (206, 135, 70)
OWL_DARK   = (176, 107, 50)
OWL_FACE   = (247, 221, 180)
OWL_BELLY  = (240, 206, 160)
BEAK       = (244, 166, 58)
BEAK_DARK  = (214, 133, 36)
BLUSH      = (238, 150, 130)

APRON      = (246, 231, 203)
APRON_TRIM = (214, 109, 99)

MUG        = (250, 245, 235)
MUG_SHADE  = (226, 214, 198)
COFFEE     = (122, 72, 40)
COFFEE_DK  = (92, 52, 28)
FOAM       = (253, 248, 237)
FOAM_SHADE = (228, 205, 174)

STEEL      = (228, 231, 236)
STEEL_DK   = (186, 192, 201)
MILK       = (255, 253, 248)

CHALK_BD   = (74, 86, 80)
CHALK      = (238, 238, 230)


def font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), int(size * S))


# --------------------------------------------------------------------------
# drawing helpers -- all coordinates are in 1024-space, scaled here
# --------------------------------------------------------------------------

_XF = [1.0, 0.0, 0.0]          # zoom, dx, dy -- applied to everything drawn


def set_zoom(z=1.0, px=0.0, py=0.0):
    """Scale subsequent drawing by z about the pivot (px, py)."""
    _XF[0] = z
    _XF[1] = px - z * px
    _XF[2] = py - z * py


def sc(pts):
    z, dx, dy = _XF
    return [((x * z + dx) * S, (y * z + dy) * S) for (x, y) in pts]


def poly(d, pts, fill=None, outline=INK, w=7):
    p = sc(pts)
    if fill is not None:
        d.polygon(p, fill=fill)
    if outline is not None and w:
        d.line(p + [p[0]], fill=outline, width=int(w * S * _XF[0]), joint="curve")


def line(d, pts, color=INK, w=7, closed=False):
    p = sc(pts)
    if closed:
        p = p + [p[0]]
    w = w * _XF[0]
    d.line(p, fill=color, width=int(w * S), joint="curve")
    rr = w * S / 2.0
    for (x, y) in p:
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=color)


def ellipse(d, cx, cy, rx, ry, fill=None, outline=INK, w=7):
    (x0, y0), (x1, y1) = sc([(cx - rx, cy - ry), (cx + rx, cy + ry)])
    d.ellipse([x0, y0, x1, y1], fill=fill, outline=outline,
              width=int(w * S * _XF[0]) if outline else 0)


def circle_pts(cx, cy, rx, ry, n=180, a0=0.0, a1=2 * math.pi):
    return [(cx + rx * math.cos(a0 + (a1 - a0) * i / n),
             cy + ry * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def bez(p0, p1, p2, p3, n=60):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        out.append((u * u * u * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t * t * t * p3[0],
                    u * u * u * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t * t * t * p3[1]))
    return out


def ribbon(d, spine, widths, fill, outline=INK, w=6):
    """A tapered stroke: spine points + per-point half-width -> filled shape."""
    left, right = [], []
    n = len(spine)
    for i, (x, y) in enumerate(spine):
        j = min(max(i, 1), n - 1)
        dx = spine[j][0] - spine[j - 1][0]
        dy = spine[j][1] - spine[j - 1][1]
        m = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / m, dx / m
        hw = widths[i]
        left.append((x + nx * hw, y + ny * hw))
        right.append((x - nx * hw, y - ny * hw))
    poly(d, left + right[::-1], fill=fill, outline=outline, w=w)


def catmull(anchors, n=18):
    """Smooth closed curve through the given anchor points."""
    m = len(anchors)
    out = []
    for i in range(m):
        p0 = anchors[(i - 1) % m]
        p1 = anchors[i]
        p2 = anchors[(i + 1) % m]
        p3 = anchors[(i + 2) % m]
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            out.append((
                0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t
                       + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                       + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3),
                0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t
                       + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                       + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)))
    return out


def ruffle(pts, bumps=22, amp=5.0, phase=0.0, only=None):
    """Push each point along its outward normal by a sine of arc position,
    so the silhouette gets a soft feathery edge instead of a clean oval."""
    n = len(pts)
    cx = sum(p[0] for p in pts) / n
    cy = sum(p[1] for p in pts) / n
    out = []
    for i, (x, y) in enumerate(pts):
        dx, dy = x - cx, y - cy
        m = math.hypot(dx, dy) or 1.0
        a = 2 * math.pi * i / n
        k = amp * (math.sin(bumps * a + phase) + 0.4 * math.sin(2.3 * bumps * a + 1.7))
        if only is not None and not only(x, y):
            k = 0.0
        out.append((x + dx / m * k, y + dy / m * k))
    return out


def ruffled(cx, cy, rx, ry, bumps=20, amp=6.0, phase=0.0, n=360):
    """Ruffled oval."""
    return ruffle(circle_pts(cx, cy, rx, ry, n=n)[:-1],
                  bumps=bumps, amp=amp * rx / 100.0, phase=phase)


def heart_pts(scale=1.0, cx=0.0, cy=0.0, n=220):
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x = 16 * math.sin(t) ** 3
        y = -(13 * math.cos(t) - 5 * math.cos(2 * t)
              - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((cx + x * scale, cy + y * scale))
    return pts


def crooked_heart(cx, cy, scale, rot_deg, n=300, lobe=0.34, sag=1.7,
                  tip=6.5, wob=(0.60, 0.40), notch=0.0, squash=1.0):
    """Unmistakably a heart, unmistakably a disaster: one lobe swollen, the
    other collapsed, the tip dragged sideways, the whole thing tipped over.
    Every distortion is smooth, so the top notch survives and it still reads
    as a heart rather than a splat."""
    rot = math.radians(rot_deg)
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) \
            - 2 * math.cos(3 * t) - math.cos(4 * t)          # +y is up
        s = 1.0 / (1.0 + math.exp(-x / 2.6))                  # 0 left, 1 right
        x *= 1.26 - 1.35 * lobe * s   # left lobe swollen, right one pinched
        y *= 1.08 - 0.65 * lobe * s   # and the right side sags
        y -= sag * s                  # ... visibly lower than the left
        # deepen the top notch so the two lobes stay legible
        if notch:
            y -= notch * math.exp(-(x * x) / 10.0) * max(0.0, y) / 14.0
        # drag the tip out sideways
        tp = max(0.0, (-y - 2.0) / 16.0) ** 1.3
        x += tp * tip
        y -= tp * 1.2
        # hand-poured wobble, not a geometric curve
        wb = wob[0] * math.sin(5 * t + 1.1) + wob[1] * math.sin(8 * t + 2.4)
        rr = math.hypot(x, y) or 1.0
        x += wb * x / rr * 1.5
        y += wb * y / rr * 1.5
        xr = x * math.cos(rot) - y * math.sin(rot)
        yr = x * math.sin(rot) + y * math.cos(rot)
        # lie the heart down on the foreshortened coffee surface
        pts.append((cx + xr * scale, cy - yr * scale * squash))
    return pts


# --------------------------------------------------------------------------
# scene pieces
# --------------------------------------------------------------------------

def background(img, d):
    # vertical warm wash
    top = Image.new("RGB", (1, W), WALL_TOP)
    tp = top.load()
    for y in range(W):
        t = y / (W - 1)
        tp[0, y] = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t) for i in range(3))
    img.paste(top.resize((R, R), Image.BILINEAR), (0, 0))

    # soft morning glow behind the owl
    glow = Image.new("RGB", (R, R), WALL_TOP)
    gd = ImageDraw.Draw(glow)
    gd.ellipse([(96) * S, (118) * S, (660) * S, (700) * S], fill=GLOW)
    glow = glow.filter(ImageFilter.GaussianBlur(70 * S / 4))
    img.paste(Image.blend(img.convert("RGB"), glow, 0.55))

    # faint sunbeam wedges, very low contrast
    beam = (255, 246, 219)
    for i, (x0, x1) in enumerate([(-40, 150), (180, 300)]):
        poly(d, [(x0, 0), (x1, 0), (x1 + 170, 560), (x0 + 120, 560)],
             fill=beam, outline=None, w=0)


def chalkboard(d):
    # small cafe sign, top-left: cheap context, no clutter
    bx, by, bw, bh = 56, 96, 232, 150
    poly(d, [(bx, by), (bx + bw, by - 10), (bx + bw + 6, by + bh), (bx - 4, by + bh + 8)],
         fill=CHALK_BD, outline=INK, w=7)
    f = font("GochiHand-Regular.ttf", 44)
    d.text(((bx + 26) * S, (by + 16) * S), "LATTE ART", font=f, fill=CHALK)
    f2 = font("GochiHand-Regular.ttf", 34)
    d.text(((bx + 30) * S, (by + 76) * S), "day one", font=f2, fill=(205, 212, 200))
    line(d, [(bx + 28, by + 66), (bx + 196, by + 60)], color=(190, 200, 190), w=4)


def counter(d):
    # counter top band + front face: the owl stands on it, so it goes down
    # early and everything else sits on the same foot line (y ~ 806)
    poly(d, [(-10, 744), (1034, 726), (1034, 896), (-10, 912)],
         fill=COUNTER_HI, outline=None, w=0)
    poly(d, [(-10, 896), (1034, 880), (1034, 1034), (-10, 1034)],
         fill=COUNTER, outline=None, w=0)
    line(d, [(-10, 744), (1034, 726)], color=INK, w=8)
    line(d, [(-10, 898), (1034, 882)], color=INK, w=7)
    # wood grain, sparse
    for (y, x0, x1) in ((790, 40, 250), (848, 60, 300), (820, 900, 1010),
                        (952, 70, 300), (990, 700, 1000)):
        line(d, [(x0, y), (x1, y - 5)], color=COUNTER_LO, w=5)


MUG_CX, MUG_CY = 712, 674
MUG_RX, MUG_RY = 156, 74
SPOUT = (727, 514)
FOOT = 826            # the counter-top line everything stands on

HEAD_X, HEAD_Y = 348, 430
BODY_X, BODY_Y = 352, 654


def owl(d):
    """Tiny sleepy owl barista, standing on the counter, left of centre.

    Built as a big round head on a smaller pear body (chibi proportions) with
    cream eye patches rather than a full facial disc, so the head still reads
    as a feathered owl instead of a hood.
    """

    # ---- contact shadow, so the owl sits on the counter ----
    ellipse(d, 356, FOOT - 4, 132, 22, fill=COUNTER_LO, outline=None, w=0)

    # ---- talons, poking out below the body ----
    for fx in (312, 396):
        poly(d, catmull([(fx - 34, 782), (fx + 34, 782), (fx + 40, FOOT - 6),
                         (fx, FOOT), (fx - 40, FOOT - 6)], n=8),
             fill=BEAK, outline=INK, w=6)
        for tx in (-20, 0, 20):
            line(d, [(fx + tx, 796), (fx + tx * 1.35, FOOT - 4)], color=BEAK_DARK, w=5)

    # ---- body: a small pear under a big head ----
    body = catmull([(BODY_X, 522), (438, 560), (470, 652), (456, 762),
                    (BODY_X, 800), (248, 762), (234, 652), (266, 560)], n=16)
    poly(d, ruffle(body, bumps=15, amp=5.5, phase=0.6), fill=OWL_BODY, outline=INK, w=8)
    poly(d, ruffled(BODY_X, 676, 94, 108, bumps=12, amp=4.0, phase=2.1),
         fill=OWL_BELLY, outline=None, w=0)

    # ---- ear tufts: one perked, one flopped over (drowsy asymmetry) ----
    left_tuft = bez((262, 372), (236, 332), (234, 292), (256, 282)) \
        + bez((256, 282), (278, 312), (300, 338), (316, 356))
    poly(d, left_tuft, fill=OWL_BODY, outline=INK, w=7)
    right_tuft = bez((404, 348), (438, 312), (480, 298), (498, 308)) \
        + bez((498, 308), (476, 334), (450, 358), (428, 378))
    poly(d, right_tuft, fill=OWL_BODY, outline=INK, w=7)

    # ---- head ----
    head = catmull([(HEAD_X, 300), (HEAD_X + 98, 334), (HEAD_X + 136, 428),
                    (HEAD_X + 96, 524), (HEAD_X, 556), (HEAD_X - 96, 524),
                    (HEAD_X - 136, 428), (HEAD_X - 98, 334)], n=16)
    poly(d, ruffle(head, bumps=15, amp=5.0, phase=1.9), fill=OWL_BODY, outline=INK, w=8)

    # one stray bed-head feather, curled over -- ruffled, not spiky
    poly(d, bez((336, 300), (344, 266), (372, 252), (386, 266))
         + bez((386, 266), (370, 274), (358, 288), (356, 302)),
         fill=OWL_BODY, outline=INK, w=6)

    # ---- eye patches: the classic owl mask ----
    patch = circle_pts(302, 418, 60, 62, n=120, a0=math.pi * 0.58, a1=math.pi * 2.02) \
        + circle_pts(396, 420, 60, 62, n=120, a0=math.pi * 0.98, a1=math.pi * 2.44)
    poly(d, patch, fill=OWL_FACE, outline=INK, w=6)

    # ---- eyes: both aimed down at the mug, the right one half-shut ----
    # open eye
    ellipse(d, 302, 420, 42, 44, fill=MILK, outline=INK, w=6)
    ellipse(d, 312, 436, 23, 24, fill=INK, outline=None, w=0)
    ellipse(d, 320, 428, 8, 8, fill=MILK, outline=None, w=0)
    ellipse(d, 305, 446, 5, 5, fill=MILK, outline=None, w=0)
    poly(d, circle_pts(302, 420, 44, 46, n=90, a0=math.pi, a1=2 * math.pi)
         + [(347, 404), (257, 404)], fill=OWL_FACE, outline=None, w=0)
    line(d, bez((257, 402), (280, 384), (324, 384), (346, 404)), color=INK, w=8)

    # half-shut eye -- the drowsy one, lid down past the middle
    ellipse(d, 396, 422, 42, 44, fill=MILK, outline=INK, w=6)
    ellipse(d, 402, 438, 22, 23, fill=INK, outline=None, w=0)
    ellipse(d, 410, 430, 8, 8, fill=MILK, outline=None, w=0)
    poly(d, circle_pts(396, 422, 44, 46, n=90, a0=math.pi, a1=2 * math.pi)
         + [(441, 426), (351, 424)], fill=OWL_FACE, outline=None, w=0)
    line(d, bez((351, 422), (374, 438), (419, 440), (442, 424)), color=INK, w=10)
    for (ax, ay, dx, dy) in ((366, 428, -13, 9), (390, 438, -5, 14),
                             (416, 438, 5, 14), (438, 428, 13, 9)):
        line(d, [(ax, ay), (ax + dx, ay + dy)], color=INK, w=5)

    # ---- beak ----
    poly(d, [(326, 464), (372, 464), (349, 514)], fill=BEAK, outline=INK, w=6)
    line(d, [(335, 480), (363, 480)], color=BEAK_DARK, w=4)

    # ---- blush ----
    ellipse(d, 248, 472, 28, 16, fill=BLUSH, outline=None, w=0)
    ellipse(d, 450, 474, 26, 15, fill=BLUSH, outline=None, w=0)

    # ---- apron: narrower than the body, curved hem above the feet ----
    apron = catmull([(290, 586), (352, 576), (414, 586), (428, 658),
                     (434, 740), (396, 772), (352, 780), (308, 772),
                     (270, 740), (276, 658)], n=14)
    poly(d, apron, fill=APRON, outline=INK, w=7)
    # a soft fold so the cloth does not read as a flat panel
    line(d, bez((308, 618), (302, 676), (306, 724), (318, 760)),
         color=(228, 212, 184), w=6)
    # straps up over the shoulders
    for s in (-1, 1):
        ribbon(d, bez((352 + s * 62, 588), (352 + s * 74, 552),
                      (352 + s * 70, 522), (352 + s * 50, 506)),
               [9] * 61, fill=APRON, outline=INK, w=6)
    # waist tie, curved to follow the body + a bow on the hip
    poly(d, catmull([(274, 666), (352, 658), (430, 666), (432, 696),
                     (352, 688), (272, 696)], n=12),
         fill=APRON_TRIM, outline=INK, w=6)
    for s in (-1, 1):
        poly(d, bez((430, 680), (464, 680 + s * 6), (484, 680 + s * 28), (452, 680 + s * 32))
             + bez((452, 680 + s * 32), (442, 680 + s * 20), (438, 680 + s * 10), (430, 680)),
             fill=APRON_TRIM, outline=INK, w=6)
    # pocket + a coffee bean (no second heart to compete with the gag)
    line(d, [(326, 716), (326, 750), (380, 750), (380, 716)], color=INK, w=5)
    ellipse(d, 353, 733, 15, 10, fill=OWL_DARK, outline=INK, w=5)
    line(d, [(342, 733), (364, 733)], color=INK, w=4)

    # ---- left wing: steadying, pressed against the apron ----
    wing = bez((252, 592), (218, 640), (214, 700), (234, 756)) \
        + [(250, 736), (260, 766), (274, 738), (284, 762)] \
        + bez((284, 762), (288, 696), (282, 642), (272, 596))
    poly(d, wing, fill=OWL_BODY, outline=INK, w=7)
    line(d, [(236, 644), (254, 658)], color=OWL_DARK, w=5)
    line(d, [(230, 686), (250, 700)], color=OWL_DARK, w=5)


def _pitcher_shape(scale, rot_deg, px, py):
    """Build the milk pitcher in a local frame, then rotate/translate it."""
    rot = math.radians(rot_deg)

    def place(pts):
        out = []
        for (x, y) in pts:
            x, y = x * scale, y * scale
            out.append((px + x * math.cos(rot) - y * math.sin(rot),
                        py + x * math.sin(rot) + y * math.cos(rot)))
        return out

    body = catmull([(-78, -112), (0, -126), (78, -112), (64, 0),
                    (56, 112), (0, 128), (-56, 112), (-64, 0)], n=14)
    spout = [(70, -116), (176, -70), (78, -28)]
    handle = bez((-72, -84), (-152, -72), (-158, 14), (-80, 36))
    rim = [(-78, -112), (0, -126), (78, -112)]
    shine = [(-30, -70), (-18, 70)]
    return (place(body), place(spout), place(handle),
            place(rim), place(shine))


def arm_and_pitcher(d):
    """The raised wing and the pitcher it is gripping."""
    body, spout, handle, rim, shine = _pitcher_shape(0.60, 62.0, 640, 440)

    # wing reaching up from the shoulder to the handle: a curved, tapering
    # crescent, so it reads as a wing rather than a plank
    spine = bez((452, 664), (534, 620), (582, 514), (598, 418))
    n = len(spine)
    widths = [40 - 18 * (i / (n - 1)) ** 0.8 for i in range(n)]
    ribbon(d, spine, widths, fill=OWL_BODY, outline=INK, w=7)
    for t in (0.38, 0.58, 0.76):
        i = int(t * (n - 1))
        x, y = spine[i]
        line(d, [(x - 20, y + 6), (x + 4, y - 4)], color=OWL_DARK, w=5)

    poly(d, spout, fill=STEEL, outline=INK, w=8)
    poly(d, body, fill=STEEL, outline=INK, w=8)
    line(d, handle, color=INK, w=18)
    line(d, handle, color=STEEL_DK, w=9)
    line(d, rim, color=INK, w=8)
    line(d, shine, color=MILK, w=11)
    poly(d, spout, fill=None, outline=INK, w=8)

    # the grip: wing tip folded over the handle
    grip = bez((590, 356), (640, 350), (658, 398), (634, 436)) \
        + bez((634, 436), (598, 436), (574, 400), (590, 356))
    poly(d, grip, fill=OWL_BODY, outline=INK, w=7)
    for (x0, y0, x1, y1) in ((600, 374, 628, 370), (602, 404, 632, 400)):
        line(d, [(x0, y0), (x1, y1)], color=OWL_DARK, w=5)


def mug(d):
    """Big ceramic mug, rim cheated open to camera so the foam reads."""
    cx, cy, rx, ry = MUG_CX, MUG_CY, MUG_RX, MUG_RY

    # contact shadow
    ellipse(d, cx + 6, FOOT - 4, 136, 22, fill=COUNTER_LO, outline=None, w=0)

    # handle (behind the body)
    for (col, wd) in ((INK, 44), (MUG, 26)):
        line(d, bez((858, 694), (930, 700), (920, 790), (844, 788)), color=col, w=wd)

    # body
    poly(d, [(cx - rx, cy), (cx - rx + 4, cy + 74), (cx - 112, cy + 152),
             (cx + 112, cy + 152), (cx + rx - 4, cy + 74), (cx + rx, cy)],
         fill=MUG, outline=INK, w=9)
    poly(d, [(cx + 56, cy + 62), (cx + rx - 6, cy + 16), (cx + rx - 12, cy + 78),
             (cx + 106, cy + 150), (cx + 40, cy + 150)],
         fill=MUG_SHADE, outline=None, w=0)

    # rim + coffee
    ellipse(d, cx, cy, rx, ry, fill=COFFEE, outline=INK, w=9)
    # crema highlight along the back of the surface
    line(d, circle_pts(cx, cy + 4, rx - 20, ry - 16, n=60,
                       a0=math.pi * 1.12, a1=math.pi * 1.74),
         color=(150, 96, 56), w=6)

    # ---- the crooked heart: legible as a heart, visibly a disaster ----
    poly(d, crooked_heart(cx - 40, cy + 6, 4.2, 29.0, lobe=0.40, sag=1.5,
                          tip=7.5, wob=(0.30, 0.22), notch=2.8, squash=0.72),
         fill=FOAM, outline=COFFEE_DK, w=5)
    # a stray dribble that missed the heart entirely
    ellipse(d, cx + 34, cy + 42, 17, 9, fill=FOAM, outline=COFFEE_DK, w=4)
    ellipse(d, cx + 58, cy + 50, 8, 5, fill=FOAM, outline=None, w=0)


def pour(d):
    """The milk stream, drawn last so it lands in the foam."""
    spine = bez(SPOUT, (762, 556), (768, 604), (786, 648))
    widths = [7 + 8 * (i / (len(spine) - 1)) ** 1.7 for i in range(len(spine))]
    ribbon(d, spine, widths, fill=MILK, outline=INK, w=6)
    # a couple of foam specks where it breaks the surface
    for (x, y, r) in ((758, 654, 7), (812, 656, 5)):
        ellipse(d, x, y, r, r * 0.6, fill=FOAM, outline=None, w=0)


def steam(d):
    for (x, y, s, flip) in ((836, 606, 1.0, 1), (792, 582, 0.8, -1)):
        p = bez((x, y), (x + 34 * flip, y - 48), (x - 34 * flip, y - 90), (x + 10 * flip, y - 142))
        line(d, p, color=(255, 250, 236), w=14)
        line(d, p, color=(226, 198, 166), w=5)


def caption(d):
    f = font("GochiHand-Regular.ttf", 62)
    txt = "close enough."
    bb = d.textbbox((0, 0), txt, font=f)
    x = (W * S - (bb[2] - bb[0])) / 2
    y = 906 * S
    for ox in (-3, 3):
        for oy in (-3, 3):
            d.text((x + ox * S, y + oy * S), txt, font=f, fill=INK)
    d.text((x, y), txt, font=f, fill=(255, 245, 224))


# --------------------------------------------------------------------------
# compose
# --------------------------------------------------------------------------

def render():
    img = Image.new("RGB", (R, R), WALL_TOP)
    d = ImageDraw.Draw(img)

    background(img, d)
    d = ImageDraw.Draw(img)
    chalkboard(d)
    counter(d)
    # the cast is drawn zoomed about the counter line so the owl, the pour
    # and the mug fill the frame at thumbnail size
    set_zoom(1.14, 468, FOOT)
    owl(d)
    arm_and_pitcher(d)
    mug(d)
    pour(d)
    steam(d)
    set_zoom()
    caption(d)

    out = img.resize((W, W), Image.LANCZOS)
    return out


def main():
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    img = render()
    path = os.path.join(here, "entry.png")
    img.save(path, "PNG", optimize=True)
    img.resize((300, 300), Image.LANCZOS).save(
        os.path.join(here, "preview_300.png"), "PNG", optimize=True)
    print("entry.png", img.size, os.path.getsize(path), "bytes")


if __name__ == "__main__":
    main()
