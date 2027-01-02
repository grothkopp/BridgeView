"""Things people bring along: blankets, rugs, candles, pictures, small lamps, cups and pots."""
import math
import numpy as np
from scene import *

GREEN, RUST, OCHRE, CREAM, NIGHT, CLAY, WINE = ((.055, .125, .085), (.40, .125, .045), (.52, .29, .085), (.62, .53, .40),
                                                (.045, .065, .125), (.42, .19, .10), (.20, .030, .035))


def throw(R, path, across, w=.62, base=CREAM, bands=(RUST, GREEN), seed=1, fringe=True):
    """Blanket lying along path (points from one end to the other), w wide in direction across."""
    path, across = spline(A(path), .018), A(across) / np.linalg.norm(across)
    rnd = np.random.default_rng(seed)
    t = np.gradient(path, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True)
    n = np.cross(t, across)
    if n[np.argmax(path[:, 2])][2] < 0:
        n = -n
    v = np.linspace(-.5, .5, 25)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    ph = rnd.uniform(0, TAU, 4)
    # soft lengthwise folds, deeper where the cloth hangs free
    hang = np.clip(1 - np.abs(n[:, 2]), .15, 1)[:, None]
    fold = .5 + .5 * (.55 * np.sin(v * 21 + ph[0] + s[:, None] * 1.3) + .45 * np.sin(v * 37 + ph[1] - s[:, None] * 2.1))
    lift = .004 + (.006 + .018 * hang) * fold
    wid = w * (1 + .03 * np.sin(s * 9 + ph[2]))[:, None] * v[None] + .012 * np.sin(s * 5 + ph[3])[:, None]
    G = path[:, None] + across * wid[..., None] + n[:, None] * lift[..., None]
    def part(i, j, col):
        for off in (0, -.006):                           # two faces make a cloth with some body
            R.add(grid(G[i:j + 1] + n[i:j + 1, None] * off, maxlen=9), 'fabric', lm=1.6, col=col)
    L, cuts = s[-1], []
    for e in (.07, .11, .17, .19):
        cuts += [np.searchsorted(s, e), np.searchsorted(s, L - e)]
    cuts = sorted({0, len(s) - 1, *map(int, cuts)})
    for k, (i, j) in enumerate(zip(cuts[:-1], cuts[1:])):
        d = min((s[i] + s[j]) / 2, L - (s[i] + s[j]) / 2)
        part(i, j, bands[0] if .11 < d < .17 else bands[-1] if .07 < d < .11 or .17 < d < .19 else base)
    if fringe:
        for e, sg in ((0, -1), (-1, 1)):
            for k in range(0, 48):
                p = np.array([np.interp(k / 47 * 24, range(25), G[e, :, c]) for c in range(3)])
                q = p + t[e] * sg * .045 + across * rnd.uniform(-.008, .008)
                R.add(tube([p, (p + q) / 2 + n[e] * .003, q], .0022, 4, up=across), 'fabric', lm=.3, col=base)


def rug(R, x, y, r, rx=None, z=0.0, cols=(GREEN, CREAM, GREEN, RUST, CREAM, NIGHT), seg=.1):
    """Round or oval woven rug with coloured rings."""
    k = (rx or r) / r
    edges = [1, .93, .905, .70, .675, .655, .30]
    def ring(r0, r1, col, h):
        m = lathe([(r0 * r, h), (r1 * r, h)], step=seg, maxlen=3)
        m.V[:, 0] *= k
        R.add(m.move(x, y, z).orient_to((x, y, 9)), 'fabric', lm=1, col=col)
    for i, c in enumerate(cols):
        ring(edges[i + 1], edges[i], c, .013)
    m = lathe([(.0005, .013), (edges[-1] * r, .013)], step=seg, maxlen=3); m.V[:, 0] *= k
    R.add(m.move(x, y, z).orient_to((x, y, 9)), 'fabric', lm=1, col=cols[0])
    m = lathe([(r, 0), (r + .008, .007), (r, .013)], step=seg); m.V[:, 0] *= k
    R.add(m.move(x, y, z).orient_out(), 'fabric', lm=.5, col=cols[0])
    n = 28                                               # woven diamonds in the wide band
    for i in range(n):
        a = TAU * i / n
        q = A([(0, -.085), (.055, 0), (0, .085), (-.055, 0)]) * r
        for f, c, h in ((1, cols[1], .0145), (.55, cols[3], .016)):
            p = q * f
            px = (.80 * r + p[:, 1]) * math.sin(a) + p[:, 0] * math.cos(a)
            py = (.80 * r + p[:, 1]) * math.cos(a) - p[:, 0] * math.sin(a)
            R.add(fan(np.column_stack([x + px * k, y + py, np.full(4, z + h)])).orient_to((x, y, 9)), 'fabric', lm=.6, col=c)


def drum(R, x, y, r=.56, h=.42):
    """Low round coffee table in hammered brass with a dark stone top."""
    R.add(lathe(rounded([(0, .03), (r * .90, .03), (r * .97, h * .5), (r * .93, h - .03), (0, h - .03)], [0, .02, .2, .02, 0], 6, False), (x, y), step=.04).orient_out(), 'brass', lm=1.3)
    R.add(cyl(r * .82, .03, (x, y, 0), .004, 48), 'darkmetal', lm=.5)
    for z in (.07, h - .07):
        R.add(lathe(rounded([(r * .90, z - .008), (r * .975, z - .008), (r * .975, z + .008), (r * .90, z + .008)], .004, 2), (x, y), step=.05), 'gold', lm=.4)
    R.add(cyl(r + .012, .012, (x, y, h - .034), .004, 72), 'gold', lm=.8)
    R.add(cyl(r, .024, (x, y, h - .024), .007, 72), 'counter', lm=1.5)
    R.disc(x, y, r * .98)


def cup(R, x, y, z, a=0, col=None):
    """Coffee cup on a saucer, with a spoon."""
    R.add(lathe(spline([(0, 0), (.03, 0), (.045, .004), (.072, .014), (.074, .016), (.045, .008), (0, .006)], .006), (x, y), step=.02).move(z=z).orient_out(), 'gloss', lm=1.6, col=col or (.80, .74, .64))
    mug(R, x, y, z + .007, a)
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    R.add(tube([(x + .056 * c - .05 * s, y + .056 * s + .05 * c, z + .018), (x + .060 * c + .045 * s, y + .060 * s - .045 * c, z + .020)], .0028, 6), 'gold', lm=.4)


def candles(R, x, y, z, seed=0, n=3):
    """Wax candles on a small brass tray."""
    rnd = np.random.default_rng(seed)
    R.add(lathe(rounded([(0, 0), (.115, 0), (.125, .014), (.118, .014), (.11, .006), (0, .006)], [0, .003, .002, .002, .003, 0], 2, False), (x, y), step=.02).move(z=z).orient_out(), 'brass', lm=1.2)
    for i in range(n):
        a = TAU * i / n + rnd.uniform(0, .6)
        px, py, h, r = x + .058 * math.cos(a), y + .058 * math.sin(a), rnd.uniform(.05, .13), rnd.uniform(.023, .032)
        R.add(lathe(rounded([(0, .006), (r, .006), (r, h), (r * .72, h - .004), (0, h - .010)], [0, .002, .005, .002, 0], 2, False), (px, py), step=.012).move(z=z).orient_out(), 'wax', lm=1.4)
        f = [(0, h - .006), (.0042, h + .004), (.0055, h + .012), (.0030, h + .024), (0, h + .034)]
        R.add(lathe(spline(f, .004), (px, py), step=.006).move(z=z).orient_out(), 'flame', lm=.3)


def pot(R, x, y, z, rnd, r=.075, col=CREAM, h=.20, n=54):
    """Small glazed pot with a plant."""
    pr = [(0, 0), (r * .72, 0), (r * .80, r * .1), (r, r * 1.35), (r, r * 1.5), (r * .9, r * 1.5), (r * .86, r * 1.25), (0, r * 1.22)]
    R.add(lathe(A(pr), (x, y), step=.02).move(z=z).orient_out(), 'gloss', lm=1.5, col=col)
    bush(R, x, y, z + r * 1.15, rnd, n, h, h * .85, .042)


def open_book(R, x, y, z, a=0, col=WINE):
    place = lambda m: m.rot('z', a).move(x, y, z)
    R.add(place(rbox(.30, .21, .008, .002, 1)), 'paint', lm=1, col=col)
    for sg in (-1, 1):
        u = np.linspace(0, .142, 9)
        zz = .010 + .016 * np.sin(np.clip(u / .05, 0, 1) * math.pi / 2) * (1 - .55 * u / .142)
        G = np.stack([np.column_stack([sg * u, np.full(9, v), zz]) for v in (-.098, .098)], 1)
        R.add(place(grid(G).orient_to((0, 0, 9))), 'paint', lm=1.2, col=(.70, .62, .48))
        for v in np.linspace(-.075, .075, 11):
            R.add(place(rbox(.108, .003, .0006, .0002, 1, (sg * .075, v, .0265 - .004 * 1))), 'paint', lm=.2, col=(.16, .12, .09))


def floor_lamp(R, x, y, h=1.55, lean=(0, 0)):
    """Brass standing lamp with a linen shade."""
    R.add(lathe(rounded([(0, 0), (.15, 0), (.15, .02), (.03, .035), (0, .035)], [0, .004, .01, .01, 0], 3, False), (x, y), step=.03).orient_out(), 'brass', lm=1.2)
    R.add(tube([(x, y, .03), (x, y, h * .5), (x, y, h)], .011, 12, up=(1, 0, 0)), 'brass', lm=.8)
    R.add(lathe([(.125, h + .05), (.128, h + .05), (.19, h - .20), (.187, h - .20)], (x, y), step=.04).orient_out(), 'shade', lm=.5)
    R.disc(x, y, .14)


def picture(R, F, s, z, w, h, seed=0):
    """Framed landscape: sky, sun, two ranges of hills."""
    sky, sun, far, near = (((.60, .34, .16), (.85, .55, .20), (.30, .17, .12), (.09, .13, .09)), ((.12, .22, .30), (.80, .70, .48), (.08, .19, .20), (.045, .08, .09)),
                           ((.66, .48, .28), (.60, .16, .07), (.38, .21, .11), (.10, .14, .09)))[seed % 3]
    rnd = np.random.default_rng(seed)
    o = [(s - w / 2, z - h / 2), (s + w / 2, z - h / 2), (s + w / 2, z + h / 2), (s - w / 2, z + h / 2)]
    to = F(A([[s, z]]), 3)[0]
    def sheet(q, d, col):
        R.add(plate(q, cell=.3, fmap=lambda p, e: F(p, d + e)).orient_to(to), 'paint', lm=1.3, col=col)
    rim(R, F, o, .030, .030, 'brass', lm=.8)
    sheet(o, .006, (.62, .55, .44))
    m = .075
    a, b, c, d = s - w / 2 + m, s + w / 2 - m, z - h / 2 + m, z + h / 2 - m
    sheet([(a, c), (b, c), (b, d), (a, d)], .009, sky)
    sheet(ellipse(.075, .075, s + w * rnd.uniform(-.16, .16), z + h * .12, 28), .011, sun)
    for k, (col, lv) in enumerate(((far, .46), (near, .26))):
        u = np.linspace(a, b, 15)
        p = rnd.uniform(0, TAU, 2)
        v = c + (d - c) * (lv + .09 * np.sin((u - a) * 9 + p[0]) + .05 * np.sin((u - a) * 21 + p[1]))
        sheet(np.vstack([[(a, c), (b, c)], np.column_stack([u, v])[::-1]]), .0125 + .0015 * k, col)
