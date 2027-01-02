"""The ship from outside: skin, windows, hangar mouths, gold edges, coils and engines.

blender -b --factory-startup -noaudio -P blender/hull.py -- --out DIR [--samples 64]
The skin is meshed from hullform.F; light (planet, coils, lamps, no sun) is baked into the
vertex colours, the sun itself is added at run time with a shadow map.
"""
import math
import os
import random
import sys
import time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
import hullform as hf
from scene import *
from rooms import quad_screen

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
OUT, SAMPLES = opt('--out', '.'), int(opt('--samples', 64))
STEP = .36
AZ = 6.0                                     # window coordinates round the pod: degrees / AZ, close to metres
R = Room('hull')
R.node = 'body'

# material: albedo, emission (bake only; the looks live in src/materials.js)
HM = dict(hull=((.07, .12, .09), None), trim=((.5, .36, .2), None), trimdark=((.10, .10, .10), None), hullblack=((.02, .02, .02), None),
          liner=((.05, .05, .05), None), slat=((.11, .12, .11), None), nozzle=((.16, .15, .14), None), champagne=((.45, .42, .38), None),
          coil=((0, 0, 0), (.10, 1.9, 1.95)), coilback=((.01, .03, .03), (.01, .22, .24)), burn=((0, 0, 0), (.4, 4.5, 4.8)),
          bowlight=((0, 0, 0), (9, 4.6, 1.5)), lampwarm=((0, 0, 0), (7, 3.6, 1.2)), tiplight=((0, 0, 0), (.3, 7, 2.)),
          hullglass=(None, None), plume=(None, None), decal=(None, None), stone=((.2, .2, .2), None), leather=((.55, .45, .33), None),
          screen=((0, 0, 0), (.02, .22, .24)), glow=((0, 0, 0), (4, 2.3, 1)), warm=((0, 0, 0), (1.6, .95, .5)), rubber=((.03, .03, .03), None))


# --------------------------------------------------------------------- skin
def surface_nets(lo, hi, h):
    """Quads on F = 0 inside the box; open where the box cuts the hull."""
    ax = [np.arange(a, b + h * .5, h) for a, b in zip(lo, hi)]
    G = np.stack(np.meshgrid(*ax, indexing='ij'), -1)
    v = np.concatenate([hf.F(g) for g in np.array_split(G, max(1, G.shape[0] // 6))])
    s = v < 0
    n = A(v.shape) - 1
    n = n.astype(int)
    acc, cnt = np.zeros((*n, 3)), np.zeros(n)
    for a in range(3):
        sl0, sl1 = [slice(None)] * 3, [slice(None)] * 3
        sl0[a], sl1[a] = slice(None, -1), slice(1, None)
        x0, x1 = v[tuple(sl0)], v[tuple(sl1)]
        cross = (x0 < 0) != (x1 < 0)
        i = np.argwhere(cross)
        t = x0[cross] / (x0[cross] - x1[cross])
        p = G[tuple(i.T)] + np.eye(3)[a] * (t * h)[:, None]
        b, c = [k for k in range(3) if k != a]
        for db in (0, 1):
            for dc in (0, 1):
                j = i.copy(); j[:, b] -= db; j[:, c] -= dc
                ok = ((j >= 0) & (j < n)).all(1)
                np.add.at(acc, tuple(j[ok].T), p[ok]); np.add.at(cnt, tuple(j[ok].T), 1)
    idx = -np.ones(n, int)
    m = cnt > 0
    idx[m] = np.arange(m.sum())
    V = acc[m] / cnt[m][:, None]
    Q = []
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3
        sl0, sl1 = [slice(None)] * 3, [slice(None)] * 3
        sl0[a], sl1[a] = slice(None, -1), slice(1, None)
        x0, x1 = s[tuple(sl0)], s[tuple(sl1)]
        for cr, flip in ((x0 & ~x1, 0), (~x0 & x1, 1)):
            i = np.argwhere(cr)
            i = i[(i[:, b] > 0) & (i[:, c] > 0) & (i[:, b] < n[b]) & (i[:, c] < n[c])]
            e = np.eye(3, dtype=int)
            q = np.stack([idx[tuple((i - e[b] * p - e[c] * r).T)] for p, r in ((1, 1), (0, 1), (0, 0), (1, 0))], 1)
            Q.append(q[:, ::-1] if flip else q)
    return V, np.concatenate(Q)


def loft_wing(s, nx=150, nu=64):
    """Outer wing as sections through the same formula."""
    x = np.r_[np.linspace(hf.WING_X - .25, 52, nx - 34, endpoint=False), np.linspace(52, hf.WX[-1] - .01, 34)]
    th = np.linspace(0, TAU, 2 * nu, endpoint=False)
    u = (1 - np.cos(th)) / 2
    le, te, zc, t = hf.wing_at(x)
    half = np.sqrt(np.maximum(hf.foil(u, hf.BLUNT), 0.003)) * np.sign(np.sin(th) + 1e-9)
    P = np.stack([np.broadcast_to(x[:, None], (len(x), len(u))), le[:, None] - (le - te)[:, None] * u, zc[:, None] + t[:, None] * half], 2)
    P[..., 0] *= s
    return P


def loft_fin(nz=60, nu=30):
    z = np.linspace(hf.FIN_Z - .25, hf.FZ[-1] - .01, nz)
    th = np.linspace(0, TAU, 2 * nu, endpoint=False)
    u = (1 - np.cos(th)) / 2
    le, te, h = hf.fin_at(z)
    half = np.sqrt(np.maximum(hf.foil(u, .55), .003)) * np.sign(np.sin(th) + 1e-9)
    return np.stack([h[:, None] * half, le[:, None] - (le - te)[:, None] * u, np.broadcast_to(z[:, None], (len(z), len(u)))], 2)


def lattice(P):
    n, m = P.shape[:2]
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m), indexing='ij')
    i, j = i.ravel(), j.ravel()
    k = (j + 1) % m
    return P.reshape(-1, 3), np.stack([i * m + j, (i + 1) * m + j, (i + 1) * m + k, i * m + k], 1)


EDGE = hf.edge()
around = lambda q: hf.around(A(q) * (AZ, 1))
inv_around = lambda P: np.stack([np.degrees(np.arctan2(P[:, 0], P[:, 1] - hf.POD[1])) / AZ, P[:, 2]], 1)
CANOPY = hf.canopy() / (AZ, 1)
PANES = [p / (AZ, 1) for p in hf.bow_panes()]
on_pod = lambda P, N: P[:, 1] > -10
up = lambda P, N: N[:, 2] > .15
OPEN = [('canopy', CANOPY, around, inv_around, on_pod)] + \
       [('dome', hf.DOME_LOOP, hf.top, lambda P: P[:, :2], up), ('grille', hf.GRILLE, hf.top, lambda P: P[:, :2], up)]
for s in (1, -1):
    fl = lambda P, N, s=s: (P[:, 0] * s > 6) & (N[:, 0] * s > .1)
    for nm, lp in (('hangar', hf.HANGAR), ('coil_f', hf.COIL_F), ('coil_a', hf.COIL_A)):
        OPEN.append((nm + 'pxs'[s], lp, lambda q, s=s: hf.side(q, s), lambda P: P[:, 1:], fl))
    for nm, lp in (('louvre', hf.LOUVRE), ('wing', hf.WING_COIL)):
        OPEN.append((nm + 'pxs'[s], lp * (s, 1), hf.top, lambda P: P[:, :2], up))
WHERE = {o[0]: o for o in OPEN}


def nearest_on(loop, q):
    a, b = loop, np.roll(loop, -1, 0)
    d = b - a
    t = np.clip(((q[:, None] - a) * d).sum(2) / np.maximum((d * d).sum(1), 1e-12), 0, 1)
    p = a + d * t[..., None]
    e = np.linalg.norm(q[:, None] - p, axis=2)
    k = e.argmin(1)
    i = np.arange(len(q))
    return p[i, k], e[i, k]


def cut(V, Q, h):
    """Move vertices near an opening onto its outline, then drop the faces inside."""
    N = hf.normal(V)
    drop = np.zeros(len(Q), bool)
    for nm, loop, f, inv, ok in OPEN:
        q = inv(V)
        lo, hi = loop.min(0) - h, loop.max(0) + h
        i = np.nonzero(((q > lo) & (q < hi)).all(1) & ok(V, N))[0]
        if not len(i):
            continue
        p, e = nearest_on(loop, q[i])
        m = e < h * .55
        P = f(p[m])
        good = np.linalg.norm(P - V[i[m]], axis=1) < h * 2.5
        V[i[m][good]] = P[good]
        ins = np.zeros(len(V), bool); ins[i] = True
        c = V[Q].mean(1)
        cand = np.nonzero(ins[Q].all(1))[0]
        drop[cand[inside(inv(c[cand]), loop)]] = True
    drop |= V[Q].mean(1)[:, 1] < -99.9                   # the nacelles end open, the nozzles go in there
    return V, Q[~drop]


# the paint sheet: see tools/livery.py for the same layout
def sheet_uv(P, chart):
    x, y, z = np.abs(P[..., 0]), P[..., 1], P[..., 2]
    v = (y + 106) / 120
    top = np.stack([x / 60 * .5, v], -1)
    side = np.stack([.5 + (z + 6) / 40 * (1365 / 4096), v], -1)
    belly = np.stack([(3415 + x / 60 * 679) / 4096, v], -1)
    front = np.stack([(900 + x * 48) / 4096, (3200 + (z + 6) * 48) / 4096], -1)
    return np.select([(chart == k)[..., None] for k in range(4)], [top, side, belly, front])


def add_skin(V, Q, node):
    N = hf.normal(V)
    p = V[Q]
    fn = np.cross(p[:, 2] - p[:, 0], p[:, 3] - p[:, 1])
    fn /= np.linalg.norm(fn, axis=1, keepdims=True) + 1e-12
    flip = (fn * N[Q].mean(1)).sum(1) < 0
    Q = Q.copy(); Q[flip] = Q[flip][:, ::-1]; fn[flip] *= -1
    c = V[Q].mean(1)
    chart = np.where(fn[:, 2] > .5, 0, np.where(fn[:, 2] < -.45, 2, 1))
    chart = np.where((c[:, 2] > 9.5) & (c[:, 1] < -40) & (np.abs(c[:, 0]) < 3) & (fn[:, 2] > -.9), 1, chart)
    chart = np.where((chart == 1) & (np.sign(c[:, 0]) * fn[:, 0] < -.1), 2, chart)
    chart = np.where((c[:, 1] > 3) & (fn[:, 1] > np.abs(fn[:, 0]) * 1.2) & (c[:, 2] < 3) & (np.abs(c[:, 0]) < 11.5), 3, chart)
    # above the gold line everything that leans up at all belongs to the top sheet, below it to flank or belly
    ez = np.concatenate([EDGE[((np.abs(a)[:, None] - EDGE) ** 2 * (1, 1, .2)).sum(2).argmin(1), 2] for a in np.array_split(c * (1, 1, 1), 40)])
    hi = (c[:, 2] > ez) & (c[:, 2] < 10) | (c[:, 1] < -40) & (np.abs(c[:, 0]) > 3) & (c[:, 2] > 4)
    chart = np.where((c[:, 1] < 2) & hi & (fn[:, 2] > np.where(c[:, 1] > -14, .4, .12)), 0, chart)
    chart = np.where((chart == 0) & (c[:, 2] < ez - .1) & (c[:, 1] > -60) & (np.abs(c[:, 0]) > 8), 1, chart)
    o = np.argsort(EDGE[:, 1]); ye = np.interp(c[:, 1], EDGE[o, 1], EDGE[o, 2])
    sh = ((c[:, 2] > ye - .05) | (fn[:, 2] > 0) & (c[:, 2] > 5)) & (c[:, 2] < 11) & (c[:, 1] < -34) & (np.abs(c[:, 0]) > 8) & (fn[:, 2] > -.8)
    chart = np.where(sh, 0, chart)
    if node == 'wing':
        chart = np.where(fn[:, 2] > 0, 0, 2)
    uv = sheet_uv(V[Q], np.repeat(chart[:, None], 4, 1))
    # quads over the centre line keep the mirrored sheet continuous
    m = Mesh(V, Q, uv, np.zeros(len(Q), int))
    R.add(m, 'hull', uv0=uv, node=node)
    R.parts[-1]['N'] = N
    return V, Q, N, fn


def skin():
    t = time.time()
    V, Q = surface_nets((-hf.WING_X, -102.6, -5.6), (hf.WING_X, 14.2, hf.FIN_Z + .1), STEP)
    V = hf.settle(V, 3)
    V, Q = cut(V, Q, STEP)
    V, Q, N, fn = add_skin(V, Q, 'body')
    # dark lining under the cap, seen through the bridge window
    c = V[Q].mean(1)
    k = (c[:, 1] > -9) & (c[:, 2] > 1.2)
    R.add(Mesh(V - N * .30, Q[k][:, ::-1], np.zeros((k.sum(), 4, 2)), np.zeros(k.sum(), int)), 'liner', node='body')
    for s in (1, -1):
        V, Q = lattice(loft_wing(s))
        V, Q = cut(V, Q, .5)
        add_skin(V, Q, 'wing')
    V, Q = lattice(loft_fin())
    add_skin(V, Q, 'body')
    print(f'skin {time.time() - t:.0f}s', sum(len(p["m"].F) for p in R.parts))


# ------------------------------------------------------------------ fittings
def outward(P, N, closed=True):
    """Sign of the sweep's sideways axis that points away from the opening."""
    T, S, B = frames(P, closed, N)
    return 1 if (S * (P - P.mean(0))).sum() > 0 else -1


def band(f, loop, a, b, h, mat='trim', lift=0.0, step=.25, closed=True, node='body', round_=.35):
    """Ribbon along a loop from a to b metres outside of it, h high."""
    L = resample(loop, step, closed)
    P = f(L); N = hf.normal(P)
    return ribbon(P, N, a, b, h, mat, lift, closed, node, round_)


def ribbon(P, N, a, b, h, mat='trim', lift=0.0, closed=True, node='body', round_=.35):
    sg = outward(P, N, closed) if closed else 1
    a, b = sorted((a * sg, b * sg))
    r = min(b - a, h + .05) * round_
    pr = rounded([(a, lift - .06), (b, lift - .06), (b, lift + h), (a, lift + h)], [0, 0, r, r], 3)
    R.add(sweep(pr, P, normals=N, closed=closed, maxlen=1e9), mat, node=node)


def well(f, loop, depth, mat='hullblack', floor='hullblack', d=None, cell=.5, node='body'):
    """Recess behind an opening; returns the inward direction."""
    L = resample(loop, .25, True)
    P = f(L)
    D = -hf.normal(P).mean(0) if d is None else A(d)
    D /= np.linalg.norm(D)
    g = grid(np.stack([P + D * t for t in np.linspace(0, depth, max(2, int(depth / .35) + 1))], 1), closed_u=True, maxlen=1e9)
    R.add(g.orient_to(P.mean(0) + D * depth / 2), mat, node=node)
    if floor:
        m = plate(loop, (), lambda q, e: f(q) + D * depth, cell=cell, chart=1e9)
        R.add(m.orient_to(P.mean(0) - D * 9), floor, node=node)
    return D


def width_at(loop, c, ax, t):
    """Extent of the loop across its long axis at stations t."""
    n = A([-ax[1], ax[0]])
    L = resample(loop, .05, True)
    u, w = (L - c) @ ax, (L - c) @ n
    lo, hi = [], []
    for x in t:
        k = np.abs(u - x) < .12
        lo.append(w[k].min()); hi.append(w[k].max())
    return n, A(lo), A(hi)


def coil(f, loop, collar=.0, depth=.9, pitch=.62, node='body', ax=None):
    """Glowing field coil behind an opening: arched bars over a dark bed."""
    D = well(f, loop, depth, floor='coilback', node=node)
    L = resample(loop, .1, True); c = L.mean(0)
    if ax is None:
        w, v = np.linalg.eigh(np.cov((L - c).T)); ax = v[:, 1]
    u = (L - c) @ ax
    t = np.arange(u.min() + .55, u.max() - .5, pitch)
    n, lo, hi = width_at(loop, c, ax, t)
    for k, (x, a, b) in enumerate(zip(t, lo, hi)):
        if b - a < .5:
            continue
        s = np.linspace(0, 1, 9)
        q = c + ax * (x + .22 * np.sin(s * np.pi))[:, None] + n * (a + .1 + (b - a - .2) * s)[:, None]
        P = f(q) + D * (.62 - .40 * np.sin(s * np.pi))[:, None]
        R.add(tube(P, .062, 7, up=-D), 'coil', node=node)
        q2 = q + ax * pitch * .5
        if k < len(t) - 1:
            R.add(tube(f(q2) + D * (.66 - .36 * np.sin(s * np.pi))[:, None], .085, 6, up=-D), 'trimdark', node=node)
    # two thin rails along the coil
    for w in (.3, .7):
        q = c + ax * t[:, None] + n * (lo + (hi - lo) * w)[:, None]
        R.add(tube(f(q) + D * .34, .035, 6, up=-D), 'trimdark', node=node)
    band(f, loop, -.02, .11, .10, 'trimdark' if collar else 'trim', node=node)
    if collar:
        band(f, loop, .09, collar, .13, 'trim', node=node, round_=.3)


def louvre(s):
    f, loop = hf.top, hf.LOUVRE * (s, 1)
    D = well(f, loop, 1.5)
    c = loop.mean(0)
    a0, a1 = A([7.6 * s, -62.6]), A([19.6 * s, -75.6])
    ax = (a1 - a0) / np.linalg.norm(a1 - a0)
    L = resample(loop, .1, True); u = (L - c) @ ax
    t = np.linspace(u.min() + 1.0, u.max() - .7, 12)
    n, lo, hi = width_at(loop, c, ax, t)
    for x, a, b in zip(t, lo, hi):
        if b - a < .5:
            continue
        v = np.linspace(0, 1, 12)
        q = c + ax * (x + .55 * np.sin(v * np.pi))[:, None] + n * (a + .06 + (b - a - .12) * v)[:, None]
        P = f(q) + D * .42
        R.add(sweep(rounded([(-.05, -.55), (.05, -.55), (.42, .30), (.32, .30)], .02, 2), P, up=-D, maxlen=1e9), 'slat')
        R.add(tube(P - D * .31 + np.r_[ax, 0] * .37 * (1 if np.cross(np.r_[ax, 0], -D)[0] is None else 1) * 0, .001, 3, up=-D), 'slat') if False else None
    band(f, loop, -.05, .30, .14, 'trimdark')
    band(f, loop, .30, .40, .12, 'trim')


def grille():
    f, loop = hf.top, hf.GRILLE
    D = well(f, loop, .8)
    for y in np.linspace(loop[:, 1].min() + .3, loop[:, 1].max() - .3, 7):
        x = np.linspace(-1.95, 1.95, 9)
        R.add(sweep(rounded([(-.03, -.2), (.03, -.2), (.16, .12), (.10, .12)], .01, 2), f(np.stack([x, np.full(9, y)], 1)) + D * .2, up=-D, maxlen=1e9), 'slat')
    for x in (-.7, .7):
        y = np.linspace(loop[:, 1].min() + .05, loop[:, 1].max() - .05, 5)
        R.add(tube(f(np.stack([np.full(5, x), y], 1)) + D * .05, .05, 6), 'trimdark')
    band(f, loop, -.03, .12, .08, 'trimdark'); band(f, loop, .12, .30, .11)


def bow():
    # bridge window: dark inner frame, broad gold rim, tinted glass
    band(around, CANOPY, -.36, .03, .05, 'hullblack', lift=-.10, step=.2)
    band(around, CANOPY, .0, .52, .17, 'trim', step=.2, round_=.45)
    m = plate(CANOPY, (), lambda q, d: (lambda P: P - hf.normal(P) * .10)(around(q)), cell=.45, chart=1e9)
    R.add(m.orient_to((0, 60, 30)), 'hullglass', node='glass')
    # sill from the window down to the bridge deck
    a = np.linspace(-112, 112, 90)
    lo = 1.55 + 1.15 * np.abs(a / 112) ** 2.6
    P0 = hf.around(np.stack([a, lo], 1)); P0 -= hf.normal(P0) * .15
    th = np.radians(a)
    P1 = np.stack([5.45 * np.sin(th), 5.45 * np.cos(th), np.full(len(a), .34)], 1)
    P0m = P0 * .7 + P1 * .3 + (0, 0, .15)
    R.add(grid(np.stack([P0, P0m, P1], 1), maxlen=1e9).orient_to((0, 0, 20)), 'hullblack')
    o = lambda q, d: np.stack([q[:, 0], np.full(len(q), -7.35), q[:, 1]], 1)
    m = plate([(-12, -1.5), (12, -1.5), (12, 8.5), (-12, 8.5)], [rrect(11.9, 4.6, .2, 0, 2.3)], o, cell=.4, chart=1e9)
    k = hf.F(m.V)[m.F[:, :3]].max(1) < -.12
    R.add(Mesh(m.V, m.F[k], m.UV[k], m.C[k]).orient_to((0, 9, 2)), 'liner')
    # display windows under the rim
    for i, lp in enumerate(PANES):
        L = resample(lp, .2, True); P = around(L); N = hf.normal(P)
        ribbon(P, N, -.05, .09, .09, 'trim')
        ribbon(P, N, -.13, -.03, .05, 'hullblack')
        k = 9
        b, t = lp[:k], lp[k:][::-1]
        G = np.stack([b * .96 + t * .04, b * .04 + t * .96], 1)
        G = around(G.reshape(-1, 2)); G = (G + hf.normal(G) * .035).reshape(k, 2, 3)
        quad_screen(R, G, (i * 5 + 2) % 12, (0, 60, 8))
    L = np.concatenate([np.stack([a_ := np.linspace(-68, 68, 60), 1.55 + 1.15 * np.abs(a_ / 112) ** 2.6 - 1.46], 1)]) / (AZ, 1)
    P = around(L); ribbon(P, hf.normal(P), -.05, .05, .07, closed=False)
    # rear arch of the cap
    c = around(A([[112 / AZ, 4.0]]))[0]
    x = np.linspace(c[0], -c[0], 60)
    P = hf.top(np.stack([x, c[1] - 1.9 * np.sqrt(np.maximum(0, 1 - (x / c[0]) ** 2)) ** 1.2], 1))
    ribbon(P, hf.normal(P), -.24, .24, .13, closed=False, round_=.45)
    # round hatch on the cap
    f = hf.top
    band(f, hf.ell(0, 1.6, 1.25, .95), 0, .08, .07, 'trim'); band(f, hf.ell(0, 1.6, .62, .62), 0, .06, .06, 'trim'); band(f, hf.ell(0, 1.6, .55, .55), -.06, 0, .05, 'trimdark')


def edges():
    """Gold line round the whole ship; on the wing it becomes the leading edge itself."""
    P = EDGE.copy()
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    P = hf.settle(P, 8)
    N = hf.normal(P, .25)
    for _ in range(12):
        P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4; N[1:-1] = (N[:-2] + 2 * N[1:-1] + N[2:]) / 4
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    for sg in (1, -1):
        for lo, hi, nd in ((0, hf.WING_X, 'body'), (hf.WING_X, 99, 'wing')):
            k = np.nonzero((EDGE[:, 0] >= lo) & (EDGE[:, 0] <= hi))[0]
            if lo:
                k = np.r_[k.min() - 1, k]        # both parts share one station
            p, n = P[k], N[k]
            T = np.gradient(p, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
            B = np.cross(T, n); B /= np.linalg.norm(B, axis=1, keepdims=True)
            # half width of the strip grows along the wing, thin at the tip
            w = np.interp(EDGE[k, 0], [0, 12, 20, 34, 50, 57, 59.2], [.24, .24, .28, .38, .40, .28, .10])
            t = np.linspace(0, TAU, 12, endpoint=False)
            G = p[:, None] + B[:, None] * (np.cos(t) * w[:, None])[..., None] + n[:, None] * (np.sin(t) * .16 - .02)[None, :, None] * np.minimum(1, w / .2)[:, None, None]
            m = grid(G, closed_v=True, maxlen=1e9)
            m = m.orient_out() if sg > 0 else mirror_x(m.orient_out())
            R.add(m, 'trim', node=nd)
    # fin: leading edge
    z = np.linspace(8.6, hf.FZ[-1] - .05, 90)
    le, te, h = hf.fin_at(z)
    p = np.stack([np.zeros(90), le, z], 1); p[:40] = hf.settle(p[:40], 8); p[:, 0] = 0
    T = np.gradient(p, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    n = np.cross(T, [1., 0, 0]); n *= np.sign(n[:, 1:2])
    w = np.interp(z, [8.6, 10, 15, 24, 31, 33.6], [.05, .34, .46, .34, .22, .08])
    t = np.linspace(0, TAU, 14, endpoint=False)
    G = p[:, None] + np.array([1., 0, 0]) * (np.cos(t) * w[:, None])[..., None] + n[:, None] * (np.sin(t) * .22 * np.minimum(1, w / .2)[:, None])[..., None]
    R.add(grid(G, closed_v=True, maxlen=1e9).orient_out(), 'trim')
    # lamps at the tips
    for c, nd in (((hf.WX[-1], hf.LE[-1] - .4, hf.ZC[-1] + .15), 'wing'), ((-hf.WX[-1], hf.LE[-1] - .4, hf.ZC[-1] + .15), 'wing'), ((0, hf.FL[-1] - .4, hf.FZ[-1] + .1), 'body')):
        q = np.linspace(-math.pi / 2, math.pi / 2, 9)
        R.add(lathe(np.stack([.24 * np.cos(q), .34 * np.sin(q)], 1), step=.12).orient_out().move(*c), 'tiplight', node=nd)
    # amber light under the chin
    k = np.nonzero((EDGE[:, 0] < 7.2))[0]
    half = EDGE[k] - (0, 0, .46)
    p = np.concatenate([(half * (-1, 1, 1))[::-1], half[1:]])
    o = np.stack([p[:, 0] * 0, p[:, 1] * 0 - 6, p[:, 2]], 1)
    d = (p - o) * (1, 1, 0); d /= np.linalg.norm(d, axis=1, keepdims=True)
    P = hf.ray(o, d, 30, out=True); N = hf.normal(P)
    ribbon(P, N, -.12, .12, .05, 'bowlight', closed=False)
    ribbon(P, N, .12, .24, .09, closed=False); ribbon(P, N, -.24, -.12, .09, closed=False)
    for sg in (1, -1):                                   # small lamps on the belly
        for x, y in ((5.2, 3.0), (7.4, -9), (8.6, -22), (8, -82)):
            p = hf.ray(A([[x * sg, y, -14]]), [0, 0, 1.], 14)[0]
            if np.isnan(p).any():
                continue
            n = hf.normal(p[None])[0]
            lp = ellipse(.55, .24, x * sg, y, 30)
            f = lambda q: hf.ray(np.column_stack([q, np.full(len(q), -14.)]), [0, 0, 1.], 14)
            P = f(lp); ribbon(P, hf.normal(P), 0, .14, .06)
            m = plate(lp, (), lambda q, e: f(q) + n * .03, cell=.3, chart=1e9)
            R.add(m.orient_to(p + n * 9), 'lampwarm')


def chair(x, y, z, k=1.0):
    for m in (rbox(.66 * k, .62 * k, .22, .09, 3, (0, 0, .30)), rbox(.60 * k, .18, .78, .08, 3, (0, -.34 * k, .48)).rot('x', 8), rbox(.34 * k, .15, .24, .06, 3, (0, -.44 * k, 1.22))):
        R.add(m.move(x, y, z), 'leather', node='domeout')
    for s in (-1, 1):
        R.add(rbox(.12, .50 * k, .24, .05, 2, (s * .38 * k, 0, .40)).move(x, y, z), 'leather', node='domeout')
    R.add(cyl(.12, .3, (x, y, z), n=12), 'champagne', node='domeout')


def dome():
    f, loop, (cx, cy, z0) = hf.top, hf.DOME_LOOP, hf.DECK
    band(f, loop, -.20, .05, .16, 'trimdark'); band(f, loop, .03, .62, .20, round_=.45); band(f, loop, .95, 1.05, .07)
    L = resample(loop, .3, True); P = f(L)
    P1 = P.copy(); P1[:, 2] = z0 - .02
    R.add(grid(np.stack([P, P1], 1), closed_u=True, maxlen=1e9).orient_to((cx, cy, z0 + 1)), 'liner')
    R.add(plate(loop, [ellipse(5.75, 5.75, cx, cy, 64)], lambda q, d: np.column_stack([q, np.full(len(q), z0 - .02)]), cell=.8, chart=1e9).orient_to((cx, cy, 30)), 'liner')
    # seen from the deck itself: a plain collar instead of glass, ribs and the outer rows of seats
    lid = lambda q, d: f(q) - (0, 0, .05)
    m = plate(loop, [ellipse(6.18, 6.18, cx, cy, 64)], lid, cell=.6, chart=1e9).orient_to((cx, cy, 30))
    R.add(m, 'hull', uv0=sheet_uv(m.V[m.F], np.zeros(m.F.shape, int)), node='cover')
    e = f(ellipse(6.18, 6.18, cx, cy, 96)) - (0, 0, .05); e1 = e.copy(); e1[:, 2] = z0 - .4
    R.add(grid(np.stack([e, e1], 1), closed_u=True, maxlen=1e9).orient_to((cx, cy, z0)), 'liner', node='cover')
    R.add(sweep(rounded([(-.07, -.05), (.07, -.05), (.07, .05), (-.07, .05)], .02, 2), e, up=(0, 0, 1), closed=True, maxlen=1e9), 'trim', node='cover')
    a, b, c = hf.DOME[0] - .1, hf.DOME[1] - .1, 4.75
    zb = 8.45
    shell = lambda az, el: np.stack([cx + a * np.cos(el) * np.sin(az), cy + b * np.cos(el) * np.cos(az), zb + c * np.sin(el)], -1)
    nor = lambda P: (lambda g: g / np.linalg.norm(g, axis=-1, keepdims=True))((P - (cx, cy, zb)) / (a * a, b * b, c * c))
    az, el = np.linspace(0, TAU, 97)[:-1], np.linspace(-.12, math.pi / 2, 26)
    G = shell(*np.meshgrid(az, el, indexing='ij'))
    R.add(grid(G, closed_u=True, maxlen=1e9).orient_to((cx, cy, 60)), 'hullglass', node='domeout')
    pr = rounded([(-.13, -.10), (.13, -.10), (.09, .09), (-.09, .09)], .03, 2)
    def rib_(P, k=1.0, closed=False):
        R.add(sweep(pr * k, P, normals=nor(P), closed=closed, maxlen=1e9), 'trim', node='domeout')
    for y in (-.62, -.22, .22, .62):                     # hoops across
        t = np.linspace(-.12, math.pi + .12, 50); k = math.sqrt(1 - y * y)
        rib_(np.stack([cx + a * k * np.cos(t), np.full(50, cy + b * y), zb + c * k * np.sin(t)], 1))
    for x in (-.5, .5):                                  # two long stringers
        t = np.linspace(-.12, math.pi + .12, 60); k = math.sqrt(1 - x * x)
        rib_(np.stack([np.full(60, cx + a * x), cy + b * k * np.cos(t), zb + c * k * np.sin(t)], 1), .85)
    e = np.full(96, .34); rib_(shell(az, e), .8, True)
    for s in (-1, 1):
        for row, ys in enumerate((7.1, 8.3)):
            for x in ((-2.2, -1.1, 0, 1.1, 2.2) if row == 0 else (-1.1, 0, 1.1)):
                chair(cx + x, cy + s * ys, z0)


def hangar_mouth(s):
    f = lambda q: hf.side(q, s)
    loop = hf.HANGAR
    L = resample(loop, .2, True); P = f(L)
    P1 = P.copy(); P1[:, 0] = 12.45 * s
    k = np.linspace(0, 1, 5)[None, :, None]
    R.add(grid(P[:, None] * (1 - k) + P1[:, None] * k, closed_u=True, maxlen=1e9).orient_to((13.5 * s, -56, 2.4)), 'trimdark')
    N = hf.normal(P)
    ribbon(P, N, -.08, .30, .16, round_=.45)
    for t, mt, w in ((.35, 'glow', .05), (.8, 'trim', .08)):
        ribbon(P * (1 - t) + P1 * t, (A([P[:, 0] * 0, loop.mean(0)[0] - P[:, 1], 2.4 - P[:, 2]]).T * (1, .3, 1) + 1e-6) / np.linalg.norm(A([P[:, 0] * 0, (loop.mean(0)[0] - P[:, 1]), 2.4 - P[:, 2]]).T * (1, .3, 1) + 1e-6, axis=1, keepdims=True), -w, w, .05, mt)


def engines():
    for s in (1, -1):
        cx, cz = hf.NAC[0] * s, hf.NAC[1]
        # lathe about the long axis: profile (radius, distance aft of y0)
        y0 = hf.NAC_END + 2.2
        def turn(prof, mat, step=.2, node='body'):
            m = lathe(prof, step=step, maxlen=1e9)
            m = m.rot('x', 90).move(cx, y0, cz)          # z -> -y
            R.add(m.orient_to((cx, y0 + 40, cz)) if False else m, mat, node=node)
        turn([(3.16, 1.2), (3.34, 1.25), (3.36, 1.6), (3.20, 1.7)], 'trim')
        turn([(3.24, 1.7), (3.20, 2.2), (3.02, 3.6), (2.92, 3.7), (2.74, 3.62), (2.62, 2.2), (2.40, .6), (1.6, -.6), (0, -.9)], 'nozzle')
        turn([(3.04, 3.52), (3.12, 3.58), (3.08, 3.76), (2.90, 3.84), (2.72, 3.74)], 'trim')
        for k in range(24):                              # segments of the nozzle
            a = TAU * k / 24
            P = np.stack([[(r + .02) * math.sin(a), (r + .02) * math.cos(a), t] for r, t in ((3.22, 1.75), (3.19, 2.3), (3.03, 3.5))])
            m = sweep([(-.03, -.03), (.03, -.03), (.03, .03), (-.03, .03)], P, up=(math.sin(a), math.cos(a), 0), maxlen=1e9)
            R.add(m.rot('x', 90).move(cx, y0, cz), 'trimdark')
        for r, t in ((2.52, 2.9), (2.46, 2.2), (2.34, 1.5), (2.18, .9)):
            q = np.linspace(0, TAU, 60, endpoint=False)
            P = np.stack([r * np.sin(q), r * np.cos(q), np.full(60, t)], 1)
            R.add(sweep([(-.05, -.05), (.05, -.05), (.05, .05), (-.05, .05)], P, closed=True, maxlen=1e9).rot('x', 90).move(cx, y0, cz), 'coil')
        turn([(0, .2), (1.2, .24), (2.0, .42)], 'burn')
    # stern plate between the engines: lip, two thrusters and a grille
    f = lambda q: hf.ray(np.stack([q[:, 0], np.full(len(q), -90.), q[:, 1]], 1), [0, -1., 0], 14, out=True)
    o = hf.rounded_poly([(-6.4, 2.6), (6.4, 2.6), (4.2, .0), (2.2, -.9), (-2.2, -.9), (-4.2, .0)], [1, 1, 1.6, 1.4, 1.4, 1.6], 8)
    P = f(resample(o, .2, True)); N = np.broadcast_to(A([0, -1., 0]), P.shape)
    ribbon(P, N, 0, .22, .22)
    R.add(plate(o, (), lambda q, d: f(q) + (0, -.05, 0), cell=.5, chart=1e9).orient_to((0, -200, 1)), 'hullblack')
    for s in (1, -1):
        y = f(A([[3.9 * s, 1.45]]))[0, 1]
        for pr, mt in (([(.95, 0), (1.02, .25), (.88, .32), (.74, .1)], 'nozzle'), ([(.80, .18), (.84, .26), (.76, .28)], 'trim'), ([(0, .05), (.74, .07)], 'burn')):
            R.add(lathe(pr, step=.1, maxlen=1e9).rot('x', 90).move(3.9 * s, y, 1.45), mt)
    for i in range(7):
        z = -.45 + i * .38; w = 1.15 + .14 * i
        x = np.linspace(-w, w, 7)
        P = f(np.stack([x, np.full(7, z)], 1)) + (0, -.12, 0)
        R.add(tube(P, .07, 7), 'coil'); R.add(tube(P + (0, .02, .19), .07, 6), 'trimdark')


def fin_coil():
    """Coil in the blunt rear edge of the fin."""
    z = np.linspace(11.0, 19.6, 60)
    _, te, h = hf.fin_at(z)
    w = .62 * np.sqrt(np.maximum(0, 1 - ((z - 15.3) / 4.35) ** 2)) * np.interp(z, [11, 20], [1.1, .75])
    c = np.stack([z * 0, te - .10, z], 1)
    T = np.gradient(c, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    n = np.cross([1., 0, 0], T); n *= -np.sign(n[:, 1:2])
    X = A([1., 0, 0])
    G = np.stack([c + X * (w * k)[:, None] + n * d for k, d in ((-1.35, -.9), (-1.35, .02), (-1, .10), (-.9, -.12), (0, -.3), (.9, -.12), (1, .10), (1.35, .02), (1.35, -.9))], 1)
    R.add(grid(G, maxlen=1e9).orient_to((0, -300, 15)), 'trim')
    G = np.stack([c + X * (w * k)[:, None] + n * d for k, d in ((-.93, -.02), (0, -.16), (.93, -.02))], 1)
    R.add(grid(G, maxlen=1e9).orient_to((0, -300, 15)), 'coilback')
    for i in range(4, 57, 3):
        s = np.linspace(-.9, .9, 7)
        R.add(tube(c[i] + X * (s * w[i])[:, None] + n[i] * (.02 + .10 * np.cos(s * 1.5))[:, None] - T[i] * (.16 * np.cos(s * 1.5))[:, None], .045, 6, up=n[i]), 'coil')


def decals():
    """Name on both shoulders, on its own small patches."""
    for s in (1, -1):
        # along: towards the stern for a reader outboard on starboard it runs bow to the right
        u, v = np.meshgrid(np.linspace(0, 1, 90), np.linspace(0, 1, 32), indexing='ij')
        L, H = 14.0, 4.2
        y = -31.6 - L * (u if s < 0 else 1 - u)          # reading direction
        inner = lambda yy: np.interp(-yy, [31.6, 38, 45.6], [10.3, 10.6, 12.0])
        x = inner(y) + H * (1 - v)
        P = hf.top(np.stack([x * s, y], -1)); P += hf.normal(P) * .07
        m = grid(P, maxlen=1e9)
        uv = np.stack([u, v], -1).reshape(-1, 2)[m.F]
        fl = (m.normals()[:, 2] < 0).mean() > .5
        if fl:
            m2 = Mesh(m.V, m.F[:, ::-1], uv[:, ::-1], m.C); uv = uv[:, ::-1]; m = m2
        R.add(m, 'decal', uv0=uv, node='body')


# ------------------------------------------------------------------- output
def objects():
    mats = {}
    for n, (c, e) in HM.items():
        m = mats[n] = bpy.data.materials.new(n)
        try:
            m.use_nodes = True
        except Exception:
            pass
        nt = m.node_tree; nt.nodes.clear()
        o = nt.nodes.new('ShaderNodeOutputMaterial')
        b = nt.nodes.new('ShaderNodeBsdfTransparent' if c is None else 'ShaderNodeEmission' if e else 'ShaderNodeBsdfDiffuse')
        if c is not None:
            b.inputs['Color'].default_value = (*(e or c), 1)
            if e:
                b.inputs['Strength'].default_value = 1
        nt.links.new(b.outputs[0], o.inputs[0])
    out = []
    keys = []
    for p in R.parts:                                    # one object per node and material keeps normals simple
        k = (p['node'], p['mat'], 'N' in p)
        if k not in keys:
            keys.append(k)
    for k in keys:
        ps = [p for p in R.parts if (p['node'], p['mat'], 'N' in p) == k]
        V, F, U, N, nv = [], [], [], [], 0
        for p in ps:
            f = p['m'].F.copy(); f[f >= 0] += nv; nv += len(p['m'].V)
            V.append(p['m'].V); F.append(f); U.append(p['uv0'] if p['uv0'] is not None else p['m'].UV); N.append(p.get('N'))
        V, F, U = np.concatenate(V), np.concatenate(F), np.concatenate(U)
        bad = ~np.isfinite(V).all(1)
        if bad.any():
            print('NaN vertices', k, bad.sum()); ok = ~bad[np.where(F < 0, F[:, :1], F)].any(1); F, U, V = F[ok], U[ok], np.nan_to_num(V)
        tot = np.where(F[:, 3] < 0, 3, 4); mask = np.arange(4)[None] < tot[:, None]
        me = bpy.data.meshes.new(f'hull_{k[0]}')
        me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype('f4').ravel())
        me.loops.add(int(tot.sum())); me.loops.foreach_set('vertex_index', F[mask].astype('i4'))
        me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(tot)[:-1]]).astype('i4'))
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', U[mask].astype('f4').ravel())
        me.color_attributes.new('Color', 'FLOAT_COLOR', 'CORNER')
        me.materials.append(mats[k[1]])
        me.update(calc_edges=True)
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
        if k[2]:
            me.normals_split_custom_set_from_vertices(np.concatenate(N).astype('f4'))
        else:
            me.set_sharp_from_angle(angle=math.radians(40))
        ob = bpy.data.objects.new(me.name, me)
        bpy.context.collection.objects.link(ob)
        ob['mat'] = k[1]
        out.append(ob)
    return out


def light_only():
    """Shapes that only light the bake: rooms behind the openings, and the planet."""
    def quad(c, a, b, col):
        me = bpy.data.meshes.new('w'); c, a, b = A(c), A(a) / 2, A(b) / 2
        me.from_pydata([tuple(c + s * a + t * b) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [], [(0, 1, 2, 3)])
        m = bpy.data.materials.new('w'); 
        try: m.use_nodes = True
        except Exception: pass
        nt = m.node_tree; nt.nodes.clear(); o = nt.nodes.new('ShaderNodeOutputMaterial'); e = nt.nodes.new('ShaderNodeEmission')
        e.inputs['Color'].default_value = (*col, 1); nt.links.new(e.outputs[0], o.inputs[0]); me.materials.append(m)
        bpy.context.collection.objects.link(bpy.data.objects.new('w', me))
    for s in (1, -1):
        quad((12.3 * s, -56, 2.5), (0, 12, 0), (0, 0, 5), (1.5, .95, .5))
    quad((0, -24, 9), (9, 0, 0), (0, 15, 0), (.8, .5, .28))
    quad((0, 0, .5), (9, 0, 0), (0, 9, 0), (.7, .45, .25))
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w
    try: w.use_nodes = True
    except Exception: pass
    nt = w.node_tree; nt.nodes.clear()
    N = nt.nodes.new
    tc, dot, rmp, bg, o = N('ShaderNodeTexCoord'), N('ShaderNodeVectorMath'), N('ShaderNodeValToRGB'), N('ShaderNodeBackground'), N('ShaderNodeOutputWorld')
    dot.operation = 'DOT_PRODUCT'; dot.inputs[1].default_value = (0, 0, -1)
    rmp.color_ramp.elements[0].position, rmp.color_ramp.elements[0].color = .32, (.016, .019, .028, 1)
    rmp.color_ramp.elements[1].position, rmp.color_ramp.elements[1].color = .37, (.17, .29, .46, 1)
    nt.links.new(tc.outputs['Generated'], dot.inputs[0]); nt.links.new(dot.outputs['Value'], rmp.inputs[0])
    nt.links.new(rmp.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], o.inputs[0])


def bake(obs):
    from build_cycles import cycles
    s = cycles(SAMPLES)
    s.cycles.use_denoising = False
    s.cycles.diffuse_bounces = 3
    s.render.bake.target = 'VERTEX_COLORS'
    s.render.bake.use_pass_direct = s.render.bake.use_pass_indirect = True
    s.render.bake.use_pass_color = False
    for ob in obs:
        me = ob.data
        n = len(me.loops)
        if ob['mat'] in ('coil', 'burn', 'bowlight', 'lampwarm', 'tiplight', 'hullglass', 'plume', 'decal', 'glow', 'screen'):
            C = np.ones((n, 4), 'f4')
            if ob['mat'] != 'decal':
                me.color_attributes['Color'].data.foreach_set('color', C.ravel()); continue
        bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
        me.color_attributes.active_color = me.color_attributes['Color']
        t = time.time()
        if ob['mat'] != 'decal':
            bpy.ops.object.bake(type='DIFFUSE')
        C = np.empty(n * 4, 'f4'); me.color_attributes['Color'].data.foreach_get('color', C); C = C.reshape(n, 4)[:, :3]
        if ob['mat'] == 'decal':
            C = C * 0 + .5
        vi = np.empty(n, 'i4'); me.loops.foreach_get('vertex_index', vi)
        # mean per vertex, then a few rounds over the edges against the grain
        nv = len(me.vertices)
        acc = np.zeros((nv, 3)); cnt = np.zeros(nv); np.add.at(acc, vi, np.nan_to_num(C)); np.add.at(cnt, vi, 1)
        c = acc / np.maximum(cnt, 1)[:, None]
        E = np.empty(len(me.edges) * 2, 'i4'); me.edges.foreach_get('vertices', E); E = E.reshape(-1, 2)
        for _ in range(16 if ob['mat'] == 'hull' else 2):
            a = c * 2; k = np.full(nv, 2.)
            np.add.at(a, E[:, 0], c[E[:, 1]]); np.add.at(a, E[:, 1], c[E[:, 0]]); np.add.at(k, E[:, 0], 1); np.add.at(k, E[:, 1], 1)
            c = a / k[:, None]
        print('bake', me.name, ob['mat'], n, f'{time.time() - t:.0f}s', c.mean(0).round(3), np.percentile(c, 99).round(2))
        C = np.column_stack([np.sqrt(np.clip(c / 4, 0, 1))[vi], np.ones(n)])
        me.color_attributes['Color'].data.foreach_set('color', C.astype('f4').ravel())


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    skin(); bow(); edges(); dome(); grille(); engines(); fin_coil(); decals()
    for s in (1, -1):
        hangar_mouth(s); louvre(s)
        for nm in ('coil_f', 'coil_a'):
            _, lp, f, *_ = WHERE[nm + 'pxs'[s]]
            coil(f, lp)
        _, lp, f, *_ = WHERE['wing' + 'pxs'[s]]
        coil(f, lp, collar=.85, node='wing', depth=.55)
    obs = objects()
    light_only()
    if '--nobake' not in argv:
        bake(obs)
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'hull.glb'), use_selection=True, export_format='GLB', export_yup=True,
                              export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_materials='EXPORT',
                              export_image_format='NONE', export_apply=False, export_animations=False, export_extras=False)
    open(os.path.join(OUT, 'hull.json'), 'w').write('{}')
    print('faces', sum(len(o.data.polygons) for o in obs))


main()
