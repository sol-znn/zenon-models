# The momentum helix's shape, measured off the zenon.network hero
# (public/refs/zenon-network/dna_000.png, 1000 x 496). Pure Python, so the
# same numbers drive the Blender bake (helix.py) and the overlay check run
# against the reference without Blender.
#
# What the reference shows: a twisted ladder. Its two rails are a blue and a
# green strand; its rungs are half violet, half green, like base pairs. The
# ladder is face on across the middle, its rails cross at x 310 and x 600,
# and at both ends it rolls up: the blue rail runs round the outside of each
# roll and the rungs there become spokes. A blue body rides the blue rail at
# (497, 197), a green body the green rail at (497, 390).
#
# Points are (x px, y px, depth px); depth is toward the viewer and is not in
# the picture, so it is chosen to make the twist and the rolls read in the
# round when the helix turns.
import math, random

SCALE = 165.0
CX, CY = 505.0, 215.0


def world(p):
    x, y, z = p
    return ((x - CX) / SCALE, (CY - y) / SCALE, z / SCALE)


# The blue rail, from the tip of the left roll outward round it, across the
# top of the ladder, through its body and round the big right roll.
BLUE = [
    (243, 207, -70), (262, 193, -66), (288, 175, -60), (312, 158, -52), (326, 172, -42),
    (321, 200, -30), (300, 232, -18), (262, 258, -6), (210, 272, 6), (155, 268, 10),
    (112, 249, 6), (104, 228, -4), (128, 200, -18), (168, 175, -32), (212, 154, -46),
    (255, 138, -56), (300, 124, -62), (345, 118, -50), (395, 120, -30), (440, 132, -14),
    (478, 162, -4), (497, 197, 0), (518, 228, -8), (548, 262, -26), (576, 291, -46),
    (604, 312, -62), (640, 326, -66), (690, 333, -62), (740, 332, -54), (790, 322, -46),
    (838, 300, -40), (876, 266, -38), (900, 222, -40), (909, 178, -46), (900, 136, -54),
    (876, 103, -64), (840, 83, -74), (795, 74, -82), (750, 77, -88), (712, 87, -90),
    (684, 97, -88), (664, 106, -84),
]

# The green rail, from its loose end at the top left down through the
# ladder's floor and up into the small inner roll on the right.
GREEN = [
    (146, 79, 30), (178, 77, 40), (212, 82, 50), (248, 96, 58), (282, 110, 62),
    (312, 125, 64), (335, 145, 60), (358, 175, 52), (375, 215, 42), (383, 260, 34),
    (388, 302, 28), (394, 340, 24), (406, 370, 22), (429, 392, 20), (460, 400, 18),
    (497, 390, 18), (530, 371, 26), (562, 346, 40), (596, 314, 56), (626, 282, 64),
    (652, 245, 66), (672, 205, 64), (686, 162, 58), (693, 125, 52), (686, 104, 46),
    (664, 108, 40), (648, 132, 34), (644, 165, 28), (654, 198, 22), (676, 222, 16),
    (708, 233, 10), (742, 230, 4),
]

# Colour stops along each rail, by control point index: (index, colour).
# Colours are linear RGB and stay under the bloom threshold.
B_DIM = (0.03, 0.02, 0.22)
B = (0.025, 0.03, 0.85)
B_HI = (0.12, 0.16, 0.88)
MAG = (0.85, 0.03, 0.62)
G_DARK = (0.0, 0.05, 0.01)
G = (0.06, 0.85, 0.06)
G_HI = (0.25, 0.88, 0.45)
BLUE_COL = [(0, B_DIM), (4, (0.05, 0.03, 0.5)), (7, B), (9, (0.02, 0.06, 0.3)), (11, (0.02, 0.1, 0.12)),
            (12, B), (12.7, MAG), (13.5, B), (15, B), (18, B_HI), (21, B), (24, B), (25, B_HI), (26.6, B), (27.2, MAG),
            (27.8, B), (30.2, B), (30.6, MAG), (31.1, B), (37, B), (40, (0.03, 0.04, 0.55)), (41, B_DIM)]
GREEN_COL = [(0, (0.02, 0.04, 0.03)), (1, (0.06, 0.06, 0.08)), (1.6, (0.4, 0.03, 0.3)), (2.2, MAG), (2.8, (0.1, 0.5, 0.2)), (4, G),
             (5, G_HI), (6, G_HI), (7, G), (11, G), (12, (0.02, 0.2, 0.03)), (13, G_DARK), (14, (0.02, 0.2, 0.03)),
             (15, G), (19, G), (22, G_HI), (24, G), (26, (0.4, 0.8, 0.5)), (28, G), (31, (0.03, 0.3, 0.05))]

BEAD_BLUE = (497, 197, 0)
BEAD_GREEN = (497, 390, 18)


def lerp(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def catmull(pts, per=16):
    """Centripetal Catmull-Rom through the points; returns (point, param)
    with param the control index as a float."""
    P = [pts[0]] + list(pts) + [pts[-1]]
    out = []

    def tj(ti, a, b):
        d = math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))
        return ti + max(d, 1e-4) ** 0.5

    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        t0 = 0.0
        t1 = tj(t0, p0, p1)
        t2 = tj(t1, p1, p2)
        t3 = tj(t2, p2, p3)
        for k in range(per):
            t = t1 + (t2 - t1) * k / per
            A1 = lerp(p0, p1, (t - t0) / (t1 - t0))
            A2 = lerp(p1, p2, (t - t1) / (t2 - t1))
            A3 = lerp(p2, p3, (t - t2) / (t3 - t2))
            B1 = lerp(A1, A2, (t - t0) / (t2 - t0))
            B2 = lerp(A2, A3, (t - t1) / (t3 - t1))
            out.append((lerp(B1, B2, (t - t1) / (t2 - t1)), i - 1 + k / per))
    out.append((pts[-1], len(pts) - 1.0))
    return out


def colour_at(stops, s):
    for (i0, c0), (i1, c1) in zip(stops, stops[1:]):
        if i0 <= s <= i1:
            t = (s - i0) / max(1e-6, i1 - i0)
            t = t * t * (3 - 2 * t)
            return lerp(c0, c1, t)
    return stops[-1][1] if s > stops[-1][0] else stops[0][1]


def dense(pts, stops, per=16):
    d = catmull(pts, per)
    L = [0.0]
    for (a, _), (b, _) in zip(d, d[1:]):
        L.append(L[-1] + math.dist(a, b))
    return [(p, s, L[i] / L[-1], colour_at(stops, s)) for i, (p, s) in enumerate(d)]


BLUE_D = dense(BLUE, BLUE_COL)
GREEN_D = dense(GREEN, GREEN_COL)


def at_x(D, x, s0, s1):
    """The point of a dense rail at image x, inside a span of control indices."""
    best = None
    for (a, sa, ua, _), (b, sb, ub, _) in zip(D, D[1:]):
        if sa < s0 or sb > s1:
            continue
        if (a[0] - x) * (b[0] - x) <= 0 and a[0] != b[0]:
            t = (x - a[0]) / (b[0] - a[0])
            best = (lerp(a, b, t), ua + (ub - ua) * t)
            break
    return best


def at_s(D, s):
    for (a, sa, ua, _), (b, sb, ub, _) in zip(D, D[1:]):
        if sa <= s <= sb:
            t = (s - sa) / max(1e-9, sb - sa)
            return lerp(a, b, t), ua + (ub - ua) * t
    return D[-1][0], 1.0


VIOLET = (0.12, 0.05, 0.55)
RUNG_G = (0.04, 0.5, 0.06)


def rungs():
    """(blue end, green end, blue u, green u, blue colour, green colour).
    Rungs run every 13 px across the face-on body, as in the reference, and
    turn into spokes round the two rolls."""
    out = []
    # The narrow stretch at the top left, green above blue.
    for x in range(170, 300, 13):
        a = at_x(BLUE_D, x, 13, 17)
        b = at_x(GREEN_D, x, 0, 5)
        if a and b:
            out.append((a[0], b[0], a[1], b[1], VIOLET, RUNG_G))
    # The face-on body between the two crossings.
    for x in range(336, 600, 13):
        a = at_x(BLUE_D, x, 16, 26)
        b = at_x(GREEN_D, x, 5, 19)
        if a and b:
            out.append((a[0], b[0], a[1], b[1], VIOLET, RUNG_G))
    # Spokes in the right roll: from the blue rim in to a hub round (735, 168).
    hub = (735.0, 168.0)
    n = 30
    for k in range(n):
        s = 25.6 + (41.0 - 25.6) * k / (n - 1)
        a, ua = at_s(BLUE_D, s)
        dx, dy = a[0] - hub[0], a[1] - hub[1]
        r = math.hypot(dx, dy)
        inner = (hub[0] + dx / r * 34, hub[1] + dy / r * 38, a[2] * 0.3 + 14)
        out.append((a, inner, ua, 1.0, VIOLET, lerp(VIOLET, RUNG_G, 0.6)))
    # Spokes in the left roll: from the blue rim in to the tip of its curl.
    hub = (246.0, 206.0)
    for k in range(14):
        s = 4.6 + (11.6 - 4.6) * k / 13
        a, ua = at_s(BLUE_D, s)
        dx, dy = a[0] - hub[0], a[1] - hub[1]
        r = math.hypot(dx, dy)
        inner = (hub[0] + dx / r * 16, hub[1] + dy / r * 11, -64)
        out.append((a, inner, ua, ua, (0.06, 0.03, 0.3), (0.08, 0.04, 0.36)))
    return out


if __name__ == '__main__':
    # Overlay check: python blender/helix_shape.py <ref> <out>
    import sys
    from PIL import Image, ImageDraw
    ref = Image.open(sys.argv[1]).convert('RGBA')
    bg = Image.new('RGBA', ref.size, (0, 0, 0, 255))
    bg.alpha_composite(ref)
    im = bg.convert('RGB')
    im = Image.blend(im, Image.new('RGB', im.size, (0, 0, 0)), 0.35)
    S = 2
    im = im.resize((im.width * S, im.height * S), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    for a, b, *_ in rungs():
        d.line([(a[0] * S, a[1] * S), (b[0] * S, b[1] * S)], fill=(255, 255, 255), width=1)
    for D, col in ((BLUE_D, (255, 120, 0)), (GREEN_D, (255, 0, 0))):
        d.line([(p[0] * S, p[1] * S) for p, *_ in D], fill=col, width=2)
    for P in (BLUE, GREEN):
        for p in P:
            d.ellipse([p[0] * S - 3, p[1] * S - 3, p[0] * S + 3, p[1] * S + 3], outline=(255, 255, 0))
    im.save(sys.argv[2])
