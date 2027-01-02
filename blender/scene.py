"""Collects parts per room, owns the material table and shared fittings."""
import math
import random
import numpy as np
from kit import *

WARM = (1.0, .76, .50)
CYAN = (.10, .85, .80)

# name: (base colour, metallic, roughness, emission colour, emission strength)
MATS = {
    'ivory':     ((.70, .66, .61), 0, .40, None, 0),
    'champagne': ((.64, .56, .47), 1, .28, None, 0),
    'steel':     ((.50, .475, .45), 1, .32, None, 0),
    'darkmetal': ((.15, .142, .135), 1, .36, None, 0),
    'bronze':    ((.30, .235, .185), 1, .32, None, 0),
    'liner':     ((.10, .095, .09), 0, .6, None, 0),
    'cockglass': ((0, 0, 0), 0, 1, None, 0),
    'brass':     ((.62, .42, .19), 1, .32, None, 0),
    'gold':      ((.83, .59, .30), 1, .24, None, 0),
    'stone':     ((.25, .24, .235), 0, .20, None, 0),
    'deck':      ((.24, .23, .22), 0, .22, None, 0),
    'marble':    ((.55, .48, .405), 0, .22, None, 0),
    'leather':   ((.66, .585, .47), 0, .42, None, 0),
    'blackglass': ((.012, .013, .015), 0, .08, None, 0),
    'counter':   ((.045, .042, .042), 0, .14, None, 0),
    'wood':      ((.115, .058, .032), 0, .36, None, 0),
    'tint':      ((0, 0, 0), 0, 1, None, 0),
    'rubber':    ((.03, .03, .03), 0, .7, None, 0),
    'grate':     ((.16, .14, .12), 1, .5, None, 0),
    'paint':     ((.8, .8, .8), 0, .55, None, 0),     # tinted by vertex colour
    'gloss':     ((.8, .8, .8), 0, .18, None, 0),     # tinted, polished
    'hullgreen': ((.022, .070, .045), 0, .22, None, 0),
    'leaf':      ((.075, .20, .035), 0, .45, None, 0),
    'fabric':    ((1, 1, 1), 0, .95, None, 0),        # woven, tinted by vertex colour
    'wax':       ((.80, .66, .46), 0, .5, (1.0, .50, .18), .25),
    'flame':     ((1, .8, .5), 0, 1, (1.0, .55, .18), 60.0),
    'glow':      ((1, .8, .6), 0, 1, (1.0, .68, .40), 6.0),
    'glowsoft':  ((1, .8, .6), 0, 1, WARM, 2.6),
    'spot':      ((1, .9, .8), 0, 1, (1.0, .74, .45), 26.0),
    'shade':     ((1, .8, .6), 0, 1, (1.0, .60, .27), 34.0),
    'cyan':      ((.2, .9, .9), 0, 1, CYAN, 90.0),
    'red':       ((.9, .1, .1), 0, 1, (1.0, .05, .03), 150.0),
    'core':      ((.2, .9, .9), 0, 1, (.05, .82, .70), 20.0),
    'screen':    ((.02, .02, .02), 0, .1, (.10, .42, .40), .55),
    'desk':      ((.02, .02, .02), 0, .1, (.08, .32, .30), .12),
    'leatherdark': ((.080, .066, .056), 0, .42, None, 0),
    'carpet':    ((.055, .075, .060), 0, .95, None, 0),
    'pearl':     ((.74, .71, .66), 0, .22, None, 0),
    'uniform':   ((1, 1, 1), 0, .82, None, 0),
    'boot':      ((1, 1, 1), 0, .22, None, 0),
    'skin':      ((1, 1, 1), 0, .5, None, 0),
    'marking':   ((.62, .45, .20), 0, .5, None, 0),
    'glowamber': ((1, .5, .1), 0, 1, (1.0, .42, .07), 5.0),
    'blueglow':  ((.2, .5, 1), 0, 1, (.10, .38, 1.0), 6.0),
    'forcefield': ((0, 0, 0), 0, 1, None, 0),
    'clear':     ((0, 0, 0), 0, 1, None, 0),
    'rear':      ((.02, .02, .02), 0, .1, (.05, .30, .48), 1.0),
}


class Room:
    def __init__(self, name, res=2048):
        self.name, self.res = name, res
        self.parts = []       # (mesh, material, lm density, tint, node)
        self.walls = []       # collision segments
        self.circles = []
        self.floors = []      # (kind, params, z)
        self.probes = []
        self.blockers = []        # shells that only exist while baking, against light leaks
        self.node = ''

    def add(self, m, mat, lm=1.0, col=None, uv0=None, node=None):
        if isinstance(m, (list, tuple)):
            m = join(m)
        if uv0 is None and mat in ('glow', 'glowsoft') and len(m.F):
            w = m.UV[..., 1]                      # -1..1 across the diffuser
            if m.strip:
                per = w.max(); hw = max(per / 4 - .01, .004)
                x = (w - per / 2 - hw) / hw
            else:
                x = 2 * (w - w.min()) / max(np.ptp(w), 1e-6) - 1
            uv0 = np.stack([m.UV[..., 0], np.clip(x, -1.5, 1.5)], 2)
        self.parts.append(dict(m=m, mat=mat, lm=lm, col=col, uv0=uv0,
                               node=self.node if node is None else node))
        return m

    def both(self, m, mat, **k):
        if isinstance(m, (list, tuple)):
            m = join(m)
        self.add(m, mat, **k)
        self.add(mirror_x(m), mat, **k)

    def wall(self, *pts, closed=False):
        p = [tuple(map(float, q[:2])) for q in pts]
        for a, b in zip(p, p[1:] + (p[:1] if closed else [])):
            if a != b:
                self.walls.append((*a, *b))

    def box(self, cx, cy, w, d, rot=0):
        c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        q = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
        self.wall(*[(cx + x * c - y * s, cy + x * s + y * c) for x, y in q], closed=True)

    def disc(self, x, y, r):
        self.circles.append((float(x), float(y), float(r)))


# ------------------------------------------------------------------ wall maps
def wallmap(path, up=0.0):
    """Map (distance along plan path, z) to the wall; +d moves to the path's left."""
    P = A(path)
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
    S = np.concatenate([[0], np.cumsum(seg)])
    d = np.empty_like(P)
    d[1:-1] = P[2:] - P[:-2]
    d[0], d[-1] = P[1] - P[0], P[-1] - P[-2]
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    N = np.stack([-d[:, 1], d[:, 0]], 1)

    def f(q, off):
        s = q[:, 0]
        x = np.interp(s, S, P[:, 0]) + np.interp(s, S, N[:, 0]) * off
        y = np.interp(s, S, P[:, 1]) + np.interp(s, S, N[:, 1]) * off
        return np.stack([x, y, q[:, 1] + up], 1)
    f.length = S[-1]
    f.at = lambda x, y: S[np.argmin(np.hypot(P[:, 0] - x, P[:, 1] - y))]
    f.path = P
    return f


def swp_n(prof, path, nor, closed=True, solid=True):
    """Sweep where profile b follows the given normals (a: away from centre)."""
    return sweep(prof, path, normals=nor, closed=closed, solid=solid)


def rim(room, fmap, loop, w=.07, h=.05, mat='champagne', glow=None, lm=1.0, inset=0.0, step=.07, node=None):
    """Raised frame around an opening. glow: (offset, width) of a light channel."""
    lp = offset(loop, w / 2 - inset)
    P, N = outline_on(fmap, lp, 0.0, step)
    b = min(w, h) * .32
    pr = rounded([(-w / 2, -.03), (w / 2, -.03), (w / 2, h), (-w / 2, h)], [0, 0, b, b], 3)
    room.add(swp_n(pr, P, N), mat, lm=lm, node=node)
    if glow:
        channel(room, fmap, offset(loop, glow[0]), glow[1], lm=lm, step=step, node=node)


def channel(room, fmap, loop, w=.05, lm=1.0, step=.07, closed=True, mat='glow', lip='champagne', node=None):
    """Flush light channel: two thin lips with a glowing diffuser between."""
    P, N = outline_on(fmap, loop, 0.0, step)
    if not closed:
        P, N = P[:-1], N[:-1]
    b = w / 2
    dif = rounded([(-b, -.01), (b, -.01), (b, .012), (-b, .012)], [0, 0, .01, .01], 3)
    room.add(swp_n(dif, P, N, closed), mat, lm=.25, node=node)
    for s in (-1, 1):
        c = s * (b + .012)
        lipf = rounded([(c - .012, -.01), (c + .012, -.01), (c + .012, .026), (c - .012, .026)],
                       [0, 0, .008, .008], 2)
        room.add(swp_n(lipf, P, N, closed), lip, lm=lm * .6, node=node)


def strip(room, path, w=.05, up=(0, 0, 1), lip='champagne', mat='glow', closed=False, lm=1.0, node=None):
    """Free light strip along a 3D path; up is the direction it shines."""
    b = w / 2
    dif = rounded([(-b, -.01), (b, -.01), (b, .010), (-b, .010)], [0, 0, .008, .008], 3)
    room.add(sweep(dif, path, up=up, closed=closed), mat, lm=.25, node=node)
    if lip:
        for s in (-1, 1):
            c = s * (b + .011)
            lipf = rounded([(c - .011, -.012), (c + .011, -.012), (c + .011, .02), (c - .011, .02)],
                           [0, 0, .007, .007], 2)
            room.add(sweep(lipf, path, up=up, closed=closed), lip, lm=lm * .6, node=node)


def spots(room, pts, zf, r=.05):
    for x, y in pts:
        z = zf(x, y)
        room.add(cyl(r, .012, (x, y, z - .012), .004, 20), 'spot', lm=.2)
        room.add(lathe(rounded([(r, 0), (r + .022, 0), (r + .022, .02), (r, .02)], .005, 2),
                       (x, y), step=.02).move(z=z - .02).flip().flip(), 'champagne', lm=.4)


# ----------------------------------------------------------------- screens
ATLAS = 4


def screen(room, P, cell, mat='screen', toward=None, span=1.0):
    """Map lattice P (u right, v up) onto one atlas cell."""
    P = A(P)
    m = grid(P, maxlen=99)
    if toward is not None:
        m = m.orient_to(toward)
    uv = m.UV
    lo, hi = uv.reshape(-1, 2).min(0), uv.reshape(-1, 2).max(0)
    q = (uv - lo) / (hi - lo)
    if cell is None:
        u0 = q
    else:
        cx, cy = cell % ATLAS, cell // ATLAS
        u0 = np.stack([(cx + .004 + q[..., 0] * .992) / ATLAS, 1 - (cy + 1 - .004 - q[..., 1] * .992) / ATLAS], 2)
    room.add(m, mat, lm=.12, uv0=u0)
    return m


def flat_screen(room, fmap, x0, x1, z0, z1, cell, d=.0, n=8, mat='screen', toward=(0, 0, 1.5)):
    s = np.linspace(x0, x1, n + 1)
    z = np.linspace(z0, z1, 3)
    P = np.stack([fmap(np.stack([s, np.full_like(s, k)], 1), d) for k in z], 1)
    screen(room, P, cell, mat, toward)


# ------------------------------------------------------------------- props
def pillow(outline, t=.08, puff=.03, edge=.03, rings=6, seg=.03):
    """Upholstered pad lying in the xy plane, back at z=0."""
    L = resample(outline, seg, True)
    c = L.mean(0)
    top = offset(L, -edge)
    # crown: the height follows the distance to the seam, not the distance to a centre point
    def dist(q):
        a, b = top, np.roll(top, -1, 0)
        ab = b - a
        k = np.clip(((q[:, None] - a) * ab).sum(2) / ((ab * ab).sum(1) + 1e-12), 0, 1)
        return np.linalg.norm(q[:, None] - (a + ab * k[..., None]), axis=2).min(1)
    span = min(np.ptp(top, axis=0)) * .5
    def fmap(q, d):
        s = np.clip(dist(q) / span, 0, 1)
        return np.column_stack([q, t + puff * s * s * (3 - 2 * s) + d])
    cell = max(seg, span * 2 / 14)
    crown = plate(top, fmap=fmap, cell=cell).orient_to((c[0], c[1], 9))
    rim = resample(top, cell, True)      # same points as the crown's edge, so the seam stays closed
    P = []
    full = offset(rim, edge)
    for a in np.linspace(0, math.pi / 2, 5):
        P.append(np.column_stack([rim + (full - rim) * math.sin(a), np.full(len(rim), t - edge * (1 - math.cos(a)))]))
    P.append(np.column_stack([full, np.full(len(rim), edge * .5)]))
    P.append(np.column_stack([rim + (full - rim) * .5, np.zeros(len(rim))]))
    return weld(join([crown, grid(np.stack(P, 1), closed_u=True).orient_to((c[0], c[1], 9))]))


def book_row(room, x, y, z, length, rnd, axis=0, depth=.17, col=None):
    """Upright books along an axis (0: x, 1: y)."""
    pal = [(.26, .035, .030), (.035, .11, .075), (.42, .20, .07), (.72, .60, .42), (.34, .07, .035),
           (.030, .055, .16), (.62, .42, .12), (.16, .09, .05), (.60, .52, .42), (.05, .14, .17)]
    p = 0
    while p < length:
        w = rnd.uniform(.022, .045)
        h = rnd.uniform(.17, .285)
        b = rbox(w * .96, depth * rnd.uniform(.85, 1), h, .005, 2)
        if rnd.random() < .12:
            b = b.rot('y', rnd.uniform(3, 8))
        if axis:
            b = b.rot('z', 90)
        room.add(b.move(x + (0 if axis else p + w / 2), y + (p + w / 2 if axis else 0), z), 'paint', lm=1.6,
                 col=rnd.choice(pal))
        p += w


def book_stack(room, x, y, z, rnd, n=3):
    for i in range(n):
        h = rnd.uniform(.03, .05)
        c = rnd.choice([(.30, .045, .035), (.62, .50, .34), (.035, .10, .08), (.04, .06, .17), (.50, .28, .08)])
        a = rnd.uniform(-12, 12)
        room.add(rbox(.2, .28, h, .006, 2).rot('z', a).move(x, y, z), 'paint', lm=1.8, col=c)
        room.add(rbox(.185, .272, h * .74, .003, 1).rot('z', a).move(x + .01, y, z + h * .13), 'paint', lm=1,
                 col=(.62, .54, .42))
        z += h


def lamp(room, x, y, z, s=1.0, dome=False):
    b = [(0, 0), (.075, 0), (.075, .015), (.045, .03), (.022, .05), (.035, .08), (.018, .11), (.013, .2), (0, .2)]
    room.add(lathe(A(b) * s, (x, y), step=.02).move(z=z).orient_out(), 'gold', lm=1.6)
    if dome:
        pr = [(0, .33), (.06, .325), (.11, .30), (.145, .255), (.152, .22), (.14, .215), (0, .215)]
    else:
        pr = [(.058, .36), (.06, .36), (.105, .19), (.102, .188), (0, .2)]
    room.add(lathe(A(pr) * s, (x, y), step=.03).move(z=z).orient_out(), 'shade', lm=.4)


def leaf(L, w, bend, fold=.25):
    t = np.linspace(0, 1, 5)
    half = w * np.sin(np.pi * np.clip(t * .93 + .07, 0, 1) ** .72)
    z = -bend * L * t ** 2
    mid = np.stack([0 * t, L * t, z], 1)
    lft = np.stack([-half, L * t, z + half * fold], 1)
    rgt = np.stack([half, L * t, z + half * fold], 1)
    return grid(np.stack([lft, mid, rgt], 1))


def place_leaf(m, p, yaw, pitch, roll=0):
    return m.rot('y', math.degrees(roll)).rot('x', math.degrees(pitch)).rot('z', math.degrees(yaw)).move(*p)


def pothos(room, x, y, z, rnd, stems=14, drop=.9, spread=.35, size=.075, out=(0, 0), crown=26):
    """Bushy crown with trailing vines; out biases vines towards the room."""
    lv, st = [], []
    for _ in range(crown):
        a, r = rnd.uniform(0, TAU), rnd.uniform(.02, spread * .55)
        p = (x + r * math.cos(a), y + r * math.sin(a), z + rnd.uniform(.04, .2))
        s = size * rnd.uniform(.8, 1.35)
        lv.append(place_leaf(leaf(s * 1.5, s * .55, .35), p, a - math.pi / 2, rnd.uniform(-.3, .7), rnd.uniform(-.4, .4)))
    for _ in range(stems):
        a = rnd.uniform(0, TAU)
        dx, dy = math.cos(a) * spread * .6 + out[0] * rnd.uniform(.5, 1), math.sin(a) * spread * .6 + out[1] * rnd.uniform(.5, 1)
        L = drop * rnd.uniform(.25, 1)
        pts = [(x, y, z + .05), (x + dx * .5, y + dy * .5, z + .13), (x + dx, y + dy, z - .02),
               (x + dx * 1.08, y + dy * 1.08, z - L * .5), (x + dx * 1.05 + rnd.uniform(-.06, .06), y + dy * 1.05, z - L)]
        c = spline(pts, .05)
        st.append(tube(c, .004, 5, up=(.3, .9, .1)))
        for k in range(3, len(c) - 1, 1):
            if rnd.random() < .85:
                b = rnd.uniform(0, TAU)
                s = size * rnd.uniform(.7, 1.25)
                lv.append(place_leaf(leaf(s * 1.45, s * .55, .4), c[k], b, rnd.uniform(-1.2, -.1), rnd.uniform(-.5, .5)))
    room.add(lv, 'leaf', lm=.3)
    room.add(st, 'leaf', lm=.1)


def bush(room, x, y, z, rnd, n=90, h=.38, r=.3, size=.06):
    lv, st = [], []
    for _ in range(n // 4):
        a = rnd.uniform(0, TAU)
        R = r * rnd.uniform(.2, 1)
        c = spline([(x, y, z), (x + .3 * R * math.cos(a), y + .3 * R * math.sin(a), z + h * .6),
                    (x + R * math.cos(a), y + R * math.sin(a), z + h * rnd.uniform(.55, 1))], .06)
        st.append(tube(c, .0035, 5, up=(.3, .9, .1)))
        for k in range(2, len(c)):
            for sd in (-1, 1):
                s = size * rnd.uniform(.7, 1.3)
                lv.append(place_leaf(leaf(s * 1.9, s * .36, .45), c[k], a - math.pi / 2 + sd * rnd.uniform(.5, 1.3),
                                     rnd.uniform(-.2, .7)))
    room.add(lv, 'leaf', lm=.3)
    room.add(st, 'leaf', lm=.1)


def planter(room, x, y, z, rnd, r=.19, h=.46, crown=.95, spread=.52, n=190, mat='champagne'):
    """Floor pot with a full plant."""
    pr = [(0, 0), (r * .72, 0), (r * .78, .015), (r, h - .03), (r, h), (r * .9, h), (r * .88, h - .05), (0, h - .05)]
    room.add(lathe(A(pr), (x, y), step=.03).move(z=z).orient_out(), mat, lm=1.4)
    bush(room, x, y, z + h - .06, rnd, n, crown, spread, .085)
    bush(room, x, y, z + h - .06, rnd, n // 2, crown * .5, spread * .8, .075)
    room.disc(x, y, r + .02)


def vase(room, x, y, z, r=.15, mat='steel'):
    pr = [(0, 0), (.45, 0), (.62, .06), (.95, .42), (1, .72), (.86, 1.05), (.55, 1.3), (.5, 1.42), (.58, 1.5),
          (.52, 1.5), (.44, 1.38), (0, 1.3)]
    room.add(lathe(spline(A(pr) * r, .02), (x, y), step=.03).move(z=z).orient_out(), mat, lm=1.5)
    return z + r * 1.4


def bowl(room, x, y, z, r=.2, mat='gold'):
    pr = [(0, 0), (.4, 0), (.42, .05), (.3, .1), (.7, .25), (1, .62), (.97, .63), (.68, .3), (0, .16)]
    room.add(lathe(A(pr) * r, (x, y), step=.03).move(z=z).orient_out(), mat, lm=1.5)


def mug(room, x, y, z, a=0):
    pr = [(0, 0), (.036, 0), (.04, .006), (.042, .095), (.039, .095), (.037, .012), (0, .012)]
    room.add(lathe(rounded(pr, [0, .004, .004, .002, .002, 0, 0], 2, closed=False), (x, y), step=.012).move(z=z).orient_out(),
             'gloss', lm=1.6, col=(.80, .74, .64))
    room.add(cyl(.037, .002, (x, y, z + .078), .0005, 24), 'gloss', lm=.6, col=(.12, .055, .025))
    t = np.linspace(-1.35, 1.35, 12)
    h = np.stack([.038 + .032 * np.cos(t), 0 * t, .05 + .03 * np.sin(t)], 1)
    room.add(tube(h, .0055, 8, up=(0, 1, 0)).rot('z', a).move(x, y, z), 'gloss', lm=1, col=(.80, .74, .64))


def rail(room, path, h=1.0, posts=1.2, mat='champagne', lower=(.35, .65), node=None, closed=False):
    P = A(path)
    z = P[:, 2:] if P.shape[1] == 3 else np.zeros((len(P), 1))
    P = P[:, :2]
    top = np.column_stack([P, z + h])
    room.add(tube(top, .028, 10, closed=closed), mat, lm=.8, node=node)
    for k in lower:
        room.add(tube(np.column_stack([P, z + h * k]), .011, 6, closed=closed), 'steel', lm=.4, node=node)
    S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    n = max(1, int(round(S[-1] / posts)))
    for s in np.linspace(0, S[-1], n + 1)[:(-1 if closed else None)]:
        x, y = np.interp(s, S, P[:, 0]), np.interp(s, S, P[:, 1])
        zz = np.interp(s, S, z[:, 0])
        room.add(cyl(.02, h, (x, y, zz), .004, 10), mat, lm=.5, node=node)
