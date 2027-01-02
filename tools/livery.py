"""Paint sheet of the hull: green plating, pale shoulders, grey spine, seams, gold bits, the name.

usage: livery.py   (numpy, scipy, pillow; writes public/tex/hull.webp and public/tex/name.webp)
The layout of the sheet matches sheet_uv() in blender/hull.py. Every texel is painted from its
point on the hull, so the patterns run on across the borders of the charts.
"""
import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd
from scipy.spatial import cKDTree
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(ROOT, 'blender'))
import hullform as hf

N = 4096
lin = lambda h: (np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255)
GREEN, DEEP, GREY, PALE, GOLD, LINE = map(lin, ('4b6a60', '3b5851', '7d8f87', 'bccdae', 'b98f58', '15211d'))
EDGE = hf.edge(1600)
S = np.r_[0, np.cumsum(np.linalg.norm(np.diff(EDGE, axis=0), axis=1))]
TREE = cKDTree(EDGE)
rng = np.random.default_rng(5)


def noise(shape, cell, seed):
    r = np.random.default_rng(seed)
    g = r.random((int(shape[0] / cell[0]) + 3, int(shape[1] / cell[1]) + 3))
    z = nd.zoom(g, (shape[0] / (g.shape[0] - 2), shape[1] / (g.shape[1] - 2)), order=3)[:shape[0], :shape[1]]
    return (z - z.mean()) / z.std()


def smooth(d, w):
    return np.clip(.5 - d / (2 * w), 0, 1)


def loop_dist(q, loop):
    """Signed distance to a closed outline, negative inside."""
    L = np.concatenate([loop, loop[:1]])
    seg = np.linalg.norm(np.diff(L, axis=0), axis=1)
    t = np.r_[0, np.cumsum(seg)]
    u = np.arange(0, t[-1], .04)
    P = np.stack([np.interp(u, t, L[:, i]) for i in (0, 1)], 1)
    lo, hi = P.min(0) - 4, P.max(0) + 4
    d = np.full(q.shape[:-1], 9.)
    k = ((q > lo) & (q < hi)).all(-1)
    e, _ = cKDTree(P).query(q[k])
    from matplotlib.path import Path
    d[k] = np.where(Path(loop).contains_points(q[k]), -e, e)
    return d


def paint(P, px, kind):
    """P: points on the hull (h, w, 3) with x >= 0; px: metres per texel."""
    sh = P.shape[:2]
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    w = px * .8
    e, i = TREE.query(P.reshape(-1, 3)); e = e.reshape(sh); i = i.reshape(sh)
    ex, ez = EDGE[i, 0], EDGE[i, 2]
    above = np.ones(sh, bool) if kind == 'top' else z > ez - .06
    if kind == 'belly':
        above = np.zeros(sh, bool)
    fin = (x < 2.6) & (z > 10.4) & (y < -42)
    col = np.broadcast_to(GREEN, (*sh, 3)).copy()
    gold = np.zeros(sh)
    line = np.zeros(sh)

    def put(c, a):
        col[:] = col + (c - col) * a[..., None]

    def gline(d, hw=.045):
        a = smooth(np.abs(d) - hw, w)
        np.maximum(gold, a, out=gold)

    def dline(d, hw=.028, k=1.0):
        np.maximum(line, smooth(np.abs(d) - hw, w) * k, out=line)

    if kind in ('side', 'belly'):
        put(DEEP, (~above & ~fin) * np.clip((y + 80) / 14, 0, 1))
    body = above & ~fin
    # grey back from the cap to the fin
    g = np.interp(-y, [6, 10, 15, 21, 27, 33, 40, 47, 60, 78, 96], [5.2, 6.1, 7.5, 9.0, 9.4, 8.4, 6.2, 4.4, 3.4, 3.1, 2.9])
    dg = np.where(body & (y < -5) & (z > 5), x - g, 9)
    arch = y - (-5.6 - 1.9 * np.sqrt(np.clip(1 - (x / 8.1) ** 2, 0, 1)) ** 1.2)
    dg = np.maximum(dg, arch)
    put(GREY, smooth(dg, w)); gline(dg + .12, .035); dline(dg, .03)
    # belts round the louvres
    if kind == 'top':
        d = loop_dist(P[..., :2], hf.LOUVRE) - hf.BELT
        put(GREY, smooth(d, w)); gline(d + .1, .035); dline(d, .03)
    # pale shoulders along the edge
    s = S[i]
    wid = np.interp(ex + np.where(y < -46, 0, 0), [0, 200], [0, 0])
    yy = EDGE[i, 1]
    wid = np.interp(-yy, [-13, -6, 4, 14, 22, 29, 36, 42, 48, 54, 60, 68, 78, 90, 104], [.85, .85, 1.0, 1.8, 3.6, 6.6, 7.9, 7.7, 6.6, 5.4, 4.3, 3.0, 2.0, 1.3, .6])
    dp = np.where(body, e - wid, 9)
    put(PALE, smooth(dp, w)); gline(dp, .05)
    dline(np.where(body & (e < wid), e - wid + .35, 9), .012, .5)
    # seams of the plating
    bodyw = np.interp(-y, [-12, 4, 20, 36, 50], [10, 10.6, 13.2, 15.4, 16.2])
    t = x / bodyw
    for k, yk in enumerate((9.5, 4.0, -1.5, -13.5, -19, -26.5, -33, -39.5, -45, -51, -58, -65, -72.5, -80, -87.5)):
        a, b = ((0, 1.1), (.42, 1.1), (0, 1.1))[k % 3]
        on = (t > a) & (t < b) | (kind != 'top')
        dline(np.where(on & ~fin & (x < 22), y - yk - .9 * np.cos(t * 2.2) + (.35 * x if y.mean() < -999 else 0), 9), .024)
    for k, (tk, ya, yb) in enumerate(((.30, 8, -16), (.56, -14, -52), (.78, 9, -30), (.68, -50, -92), (.40, -50, -90))):
        dline(np.where(body & (y < ya) & (y > yb) & (kind != 'side'), (t - tk) * bodyw + .5 * np.sin(y * .11 + k), 9), .024)
    # jogs: short gold-filled steps in the seams
    if kind == 'top':
        le, te, zc, th = hf.wing_at(x)
        u = (le - y) / (le - te)
        wing = (x > 17) & (u > -.02) & (u < 1.02)
        for uk, a, b in ((.30, 19, 56), (.62, 17, 53), (.84, 24, 50)):
            dline(np.where(wing & (x > a) & (x < b), (u - uk - .02 * np.sin(x * .5)) * (le - te), 9), .024)
        for xk in (21, 26.5, 43.5, 48.5, 53.0, 56):
            dline(np.where(wing, (x - xk - (u - .5) * 3.2) * .9, 9), .024)
    if kind == 'side':
        le, te, h = hf.fin_at(z)
        u = (le - y) / (le - te)
        for uk in (.34, .68):
            dline(np.where(fin, (u - uk) * (le - te), 9), .024)
        for zk in (13.5, 18, 22.5, 27):
            dline(np.where(fin, z - zk - (u - .5) * 3.5, 9), .024)
        put(GREY, np.where(~above & ~fin & (x > 5) & (y > -64), smooth(z - np.interp(-y, [-14, 0, 20, 40, 64], [-3.4, -2.2, -1.9, -2.2, -3.0]), w), 0) * .9)
        gline(np.where(~above & (y > -64) & (x > 5) & ~fin, z - np.interp(-y, [-14, 0, 20, 40, 64], [-3.4, -2.2, -1.9, -2.2, -3.0]), 9), .035)
    if kind == 'belly':
        for xk in (3.2, 8.5, 20, 30, 42):
            dline(x - xk, .05)
        put(GREY, smooth(np.abs(x) - 3.2, w) * .6)
    # service hatches and handles
    boxes = []
    r = np.random.default_rng(11)
    if kind == 'top':
        cand = [(r.uniform(2, 56), r.uniform(-100, 2)) for _ in range(150)]
    elif kind == 'side':
        cand = [(r.uniform(-62, 4), r.uniform(.5, 3.5)) for _ in range(8)] + [(r.uniform(-84, -62), r.uniform(12, 24)) for _ in range(9)]
    else:
        cand = []
    q = P[..., :2] if kind == 'top' else P[..., 1:]
    for c in cand:
        a, b = r.choice([(.55, .16), (.34, .34), (.9, .5), (.5, .2), (.22, .5)])
        k = (np.abs(q[..., 0] - c[0]) < 1.3) & (np.abs(q[..., 1] - c[1]) < 1.3)
        if not k.any() or (dp[k] < .3).any():
            continue
        d = np.abs(q[k] - c) - (a - .1, b - .1)
        d = np.linalg.norm(np.maximum(d, 0), axis=1) + np.minimum(d.max(1), 0) - .1
        if r.random() < .5:
            gold[k] = np.maximum(gold[k], smooth(np.abs(d) - .03, w))
        else:
            line[k] = np.maximum(line[k], smooth(np.abs(d) - .022, w))
        if r.random() < .35:
            gold[k] = np.maximum(gold[k], smooth(d + min(a, b) * .7, w))
    # the plates differ a little; streaks run with the flight direction
    n = noise(sh, (900 / 34 * .03 / px * 3, 26), 1) * .030 + noise(sh, (60, 60), 2) * .025 + noise(sh, (260, 7), 3) * .018 + noise(sh, (12, 12), 4) * .010
    col *= (1 + n)[..., None]
    halo = nd.gaussian_filter(line, 5)                   # grime along the seams
    col *= (1 - .22 * np.clip(halo * 3, 0, 1))[..., None]
    put(LINE, line * .92)
    put(GOLD, gold)
    return np.concatenate([np.clip(col, 0, 1), np.clip(gold, 0, 1)[..., None]], 2)


def upsample(G, shape):
    bad = ~np.isfinite(G).all(-1)
    if bad.any():
        k = nd.distance_transform_edt(bad, return_distances=False, return_indices=True)
        G = G[tuple(k)]
    yy = np.linspace(0, G.shape[0] - 1, shape[0]); xx = np.linspace(0, G.shape[1] - 1, shape[1])
    M = np.stack(np.meshgrid(yy, xx, indexing='ij'))
    return np.stack([nd.map_coordinates(G[..., i], M, order=1) for i in range(G.shape[-1])], -1)


def main():
    sheet = np.zeros((N, N, 4)); sheet[..., :3] = DEEP
    Y = np.linspace(-106, 14, N); ys = np.linspace(-106, 14, 480)
    # top
    xs = np.linspace(0, 60, 240)
    q = np.stack(np.meshgrid(xs, ys), -1)
    H = np.concatenate([hf.ray(np.stack([a[..., 0], a[..., 1], np.full(a.shape[:-1], 20.)], -1), [0, 0, -1.], 28) for a in np.array_split(q, 8)])
    Z = upsample(H[..., 2:], (N, 2048))[..., 0]
    X2, Y2 = np.meshgrid(np.linspace(0, 60, 2048), Y)
    le, te, zc, th = hf.wing_at(np.linspace(0, 60, 2048))    # the thin outer wing straight from its formula
    zw = zc + th * np.sqrt(np.maximum(hf.foil(np.clip((le - Y2) / (le - te), 0, 1), hf.BLUNT), 0))
    k = np.clip((X2 - 24) / 4, 0, 1); Z = Z * (1 - k) + zw * k
    sheet[:, :2048] = paint(np.stack([X2, Y2, Z], -1), 120 / N, 'top')
    # flank and fin
    zs = np.linspace(-6, 34, 200)
    q = np.stack(np.meshgrid(zs, ys), -1)
    X = np.zeros(q.shape[:2])
    low = zs < 10
    X[:, low] = hf.side(q[:, low][..., ::-1])[..., 0]
    X[:, ~low] = hf.fin_at(zs[~low])[2]
    X = upsample(np.where(np.isfinite(X), X, np.nan)[..., None], (N, 1365))[..., 0]
    Z2, Y2 = np.meshgrid(np.linspace(-6, 34, 1365), Y)
    sheet[:, 2048:3413] = paint(np.stack([X, Y2, Z2], -1), 120 / N, 'side')
    X2, Y2 = np.meshgrid(np.linspace(0, 60, 681), Y)
    sheet[:, 3415:] = paint(np.stack([X2, Y2, X2 * 0 - 3], -1), .06, 'belly')
    # face of the bow
    xs, zs = np.linspace(0, 12, 90), np.linspace(-6, 9, 110)
    q = np.stack(np.meshgrid(xs, zs), -1)
    P = hf.ray(np.stack([q[..., 0], np.full(q.shape[:-1], 16.), q[..., 1]], -1), [0, -1., 0], 24)
    P = np.stack([q[..., 0], upsample(P[..., 1:2], q.shape[:2])[..., 0], q[..., 1]], -1)
    sheet[3200:3920, 900:1476] = paint(upsample(P, (720, 576)), 1 / 48, 'front')
    im = Image.fromarray((sheet[::-1] * 255 + .5).astype('u1'), 'RGBA')
    im.save(os.path.join(ROOT, 'public/tex/hull.webp'), quality=90, method=5, exact=True)
    # channel by channel: resizing RGBA would weight the colour with alpha, which is not opacity here
    Image.merge('RGBA', [c.resize((2048, 2048), Image.LANCZOS) for c in im.split()]).save(os.path.join(ROOT, 'public/tex/hull_s.webp'), quality=90, method=5, exact=True)
    # the ship's name
    W, Hh = 2040, 600
    m = Image.new('L', (W, Hh), 0); d = ImageDraw.Draw(m)
    # the badge, same three pieces as on the start screen (24 units wide)
    for p in ([(-.7, -10.6), (-.7, -5.6), (-5.2, -3), (-5.2, 2.4), (-9.6, 4.9), (-9.6, -5.1)],
              [(.7, -10.6), (9.4, -5.5), (9.4, 4.2), (5.2, 1.7), (5.2, -3), (.7, -5.6)],
              [(-8.8, 6.1), (-4.4, 3.6), (0, 6.1), (4.6, 3.4), (8.8, 5.9), (0, 11)]):
        d.polygon([(290 + a * 26, 296 + b * 26) for a, b in p], fill=255)
    f = ImageFont.truetype('/System/Library/Fonts/Supplemental/Rockwell.ttc', 178, index=2)
    d.text((640, 272), 'AGENTIC', font=f, fill=255, anchor='ls', stroke_width=1)
    d.text((640, 496), 'EXCELLENCE', font=f, fill=255, anchor='ls', stroke_width=1)
    print('name ends at', d.textbbox((640, 496), 'EXCELLENCE', font=f, anchor='ls'), f.getname())
    im = Image.new('RGBA', (W, Hh), (18, 62, 46, 0)); im.putalpha(m)
    im.resize((1360, 400), Image.LANCZOS).save(os.path.join(ROOT, 'public/tex/name.webp'), quality=92, exact=True)


main()
